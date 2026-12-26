"""외부 API는 httpx.post를 가로채 검증한다. 실제 네트워크 호출은 없다."""

import base64
import json

import httpx
import pytest
from typer.testing import CliRunner

from md2short import _retry, cli, photo_engine, pipeline, qc, render, script_engine, state, transcript, voice
from md2short.caption_plan import Segment
from md2short.jsonio import read_json
from md2short.schema import JobConfig
from tests.test_text import make_doc

SOURCE = "애플, 3.2% 상승했습니다.\n다우는 하락했습니다."


def reply(monkeypatch, *responses):
    calls, queue = [], list(responses)

    def post(url, **kwargs):
        calls.append({"url": url, **kwargs})
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(_retry.time, "sleep", lambda s: None)
    return calls


def llm(payload):
    text = json.dumps(payload, ensure_ascii=False)
    return httpx.Response(200, json={"output": [{"type": "reasoning"}, {"content": [{"type": "output_text", "text": text}]}]})


def test_retry_recovers_then_gives_up(monkeypatch):
    calls = reply(monkeypatch, httpx.Response(429), httpx.ReadTimeout("x"), httpx.Response(200))
    assert _retry.post_with_retry("t", "http://x").status_code == 200
    assert len(calls) == 3
    calls = reply(monkeypatch, httpx.Response(500, text="boom"))
    with pytest.raises(_retry.ApiError, match="boom"):
        _retry.post_with_retry("t", "http://x")
    assert len(calls) == 4


def test_client_errors_are_not_retried(monkeypatch):
    calls = reply(monkeypatch, httpx.Response(401, text="bad key"))
    with pytest.raises(_retry.ApiError):
        _retry.post_with_retry("t", "http://x")
    assert len(calls) == 1


def generate(tmp_path):
    return script_engine.generate_script(SOURCE, api_key="k" * 20, model="m", logs_dir=tmp_path)


def test_script_accepts_faithful_output(monkeypatch, tmp_path):
    reply(monkeypatch, llm({"hook": "애플이 3.2% 올랐습니다.", "body": "다우는 내렸습니다.", "cta": ""}))
    script = generate(tmp_path)
    assert script.plan["engine"] == "openai"
    assert (tmp_path / "openai_script_raw.json").exists()


@pytest.mark.parametrize(
    "hook", ["애플이 올랐습니다.", "애플이 3.2% 올라 200달러입니다.", "Apple rose 3.2% on strong earnings today.", "애플 株価 3.2%"]
)
def test_script_falls_back_on_lost_facts_or_foreign_text(monkeypatch, tmp_path, hook):
    reply(monkeypatch, llm({"hook": hook, "body": "", "cta": ""}))
    script = generate(tmp_path)
    assert script.plan["engine"] == "fallback_extract"
    assert script.content == SOURCE


def test_scribe_is_normalised_to_ms():
    raw = {"language_code": "kor", "text": "가 나", "words": [
        {"text": "가", "start": 0.1, "end": 0.4567, "type": "word"},
        {"text": " ", "start": 0.4567, "end": 0.5, "type": "spacing"},
        {"text": "나", "start": 0.5, "end": 0.9, "type": "word"},
    ]}  # fmt: skip
    assert [(w.text, w.start, w.end) for w in transcript.parse_scribe(raw, 1000).words] == [("가", 100, 457), ("나", 500, 900)]


SEGMENT = Segment(startWord=0, endWord=1, startMs=0, endMs=900, text="트럼프가 합의를 했다")


def photo(tmp_path):
    return photo_engine.plan_photo_cues(
        [SEGMENT], 1000, job_id="j", photos_dir=tmp_path / "p", api_key="k", model="m", logs_dir=tmp_path
    )


def test_photo_moderation_retries_with_sanitised_prompt(monkeypatch, tmp_path):
    blocked = httpx.Response(400, json={"error": {"code": "moderation_blocked"}})
    image = httpx.Response(200, json={"data": [{"b64_json": base64.b64encode(b"png").decode()}]})
    calls = reply(monkeypatch, llm({"prompts": ["A signing ceremony"]}), blocked, image)
    (cue,) = photo(tmp_path)
    assert calls[1]["json"]["prompt"].startswith("Primary visual subject: Donald Trump")
    assert "Trump" not in calls[2]["json"]["prompt"]
    assert (cue["moderationStage"], cue["primaryVisualSubject"], cue["durationMs"]) == (1, "Donald Trump", 1000)


def test_photo_raises_when_everything_is_blocked(monkeypatch, tmp_path):
    blocked = httpx.Response(400, json={"error": {"code": "moderation_blocked"}})
    reply(monkeypatch, llm({"prompts": ["x"]}), blocked)
    with pytest.raises(photo_engine.PhotoEngineError):
        photo(tmp_path)


def test_state_machine(tmp_path):
    state.create(tmp_path, "j")
    with pytest.raises(ValueError):
        state.advance(tmp_path, "transcribed")
    state.advance(tmp_path, "script_generated")
    state.advance(tmp_path, "failed", error="x")
    with pytest.raises(ValueError):
        state.advance(tmp_path, "failed")


@pytest.fixture
def fake_job(monkeypatch, tmp_path):
    """음성·렌더만 대체한 pipeline 실행 환경."""
    (tmp_path / "in.md").write_text(SOURCE, encoding="utf-8")
    monkeypatch.setattr(render, "PUBLIC_DIR", tmp_path / "public")
    spoken = {}

    def synthesize(text, out_path, **_):
        spoken["doc"] = make_doc(text)
        out_path.write_bytes(b"mp3")

    monkeypatch.setattr(voice, "synthesize", synthesize)
    monkeypatch.setattr(transcript, "transcribe", lambda *a, **k: spoken["doc"])
    duration = lambda path: spoken["doc"].audio_duration_ms  # noqa: E731
    monkeypatch.setattr(render, "get_audio_duration_ms", duration)
    monkeypatch.setattr(qc, "get_duration_ms", duration)
    monkeypatch.setattr(render, "render_remotion", lambda job, props, out, log: out.write_bytes(b"mp4"))
    return tmp_path


def run_fake(root, **config):
    stages = []
    report = pipeline.run_job(
        root / "in.md", JobConfig(**config), elevenlabs_key="k", openai_key=None,
        jobs_root=root / "jobs", output_copy=root / "out" / "ret.mp4", on_stage=stages.append,
    )  # fmt: skip
    return report, stages, root / "jobs" / report["job_id"]


def test_pipeline_writes_contract_files(fake_job):
    report, stages, job = run_fake(fake_job)
    assert stages[1:] == ["script_generated", "voice_generated", "transcribed", "subtitled", "final_rendered", "qc_passed"]
    for name in ("inputs/source.md", "inputs/script.json", "logs/tts_input.txt", "transcripts/words.json",
                 "edit/caption_segments.json", "edit/emoticon_cues.json", "edit/final.mp4", "output/ret.mp4", "qc_report.json"):  # fmt: skip
        assert (job / name).is_file(), name
    assert (fake_job / "out" / "ret.mp4").is_file()
    props = read_json(fake_job / "public" / "jobs" / report["job_id"] / "props.json")
    assert props["showOpening"] and props["openingDurationMs"] == props["captionSegments"][0]["startMs"]
    assert "3.2%" in read_json(job / "transcripts" / "words.json")["text"]


def test_photo_failure_falls_back_to_emoticon(fake_job):
    report, stages, job = run_fake(fake_job, visual_mode="photo", show_opening=False)
    assert "photo_fallback" in stages and report["visual_mode"] == "emoticon"
    assert (job / "logs" / "photo_fallback.json").is_file()


def test_qc_rejects_word_timing_outside_audio():
    doc = make_doc("가 나 다")
    assert qc._check_word_order(doc, 1200)["passed"]
    assert not qc._check_word_order(doc, 700)["passed"]
    doc.words[1].start = 5000
    assert not qc._check_word_order(doc, 9000)["passed"]


def test_failure_is_recorded(fake_job, monkeypatch):
    def boom(*a):
        raise RuntimeError("render boom")

    monkeypatch.setattr(render, "render_remotion", boom)
    with pytest.raises(RuntimeError):
        run_fake(fake_job)
    (job,) = (fake_job / "jobs").iterdir()
    assert state.load(job)["status"] == "failed" and "render boom" in state.load(job)["error"]


def test_cli_validation(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("ELEVENLABS_API_KEY", "a")
    (tmp_path / "in.md").write_text(SOURCE, encoding="utf-8")
    run = lambda *args: CliRunner().invoke(cli.app, ["run", *args])  # noqa: E731
    result = run("in.md")
    assert result.exit_code == 1 and "ELEVENLABS_API_KEY" in result.output
    monkeypatch.setenv("ELEVENLABS_API_KEY", "k" * 20)
    assert run("in.md", "--visual-mode", "photo").exit_code == 1
    assert run("in.md", "--lang", "en").exit_code == 1
    assert run("in.md", "--chunk-size", "25").exit_code == 1
    assert run("none.md").exit_code == 1


def test_clean_only_touches_old_jobs(tmp_path, monkeypatch):
    monkeypatch.setattr(render, "PUBLIC_DIR", tmp_path / "public")
    jobs = tmp_path / "jobs"
    state.create(jobs / "sf_20260101_abc123", "sf_20260101_abc123")
    (jobs / "sf_notes").mkdir()
    clean = lambda *args: CliRunner().invoke(cli.app, ["clean", "--jobs-root", str(jobs), *args])  # noqa: E731
    clean("--older-than", "1h")
    clean("--older-than", "0", "--dry-run")
    assert (jobs / "sf_20260101_abc123").exists()
    clean("--older-than", "0")
    assert [p.name for p in jobs.iterdir()] == ["sf_notes"]
