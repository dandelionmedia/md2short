"""단일 job 오케스트레이션."""

import secrets
import shutil
from collections.abc import Callable
from datetime import date, datetime
from pathlib import Path

from . import (
    caption_plan, company_logo, data_extract, emoticon_map, numeric_display, opening,
    photo_engine, qc, render, script_engine, state, storyboard, transcript, tts_text, voice,
)  # fmt: skip
from .jsonio import write_json
from .schema import CTA_TEXT, JobConfig, WordsDoc
from .timing import ms_to_frames

DEFAULT_OUTPUT_COPY = Path("output/ret.mp4")
JOB_DIRS = ("inputs", "audio", "transcripts", "edit", "logs", "thumbs", "output")


def new_job_id(today: date) -> str:
    return f"sf_{today:%Y%m%d}_{secrets.token_hex(3)}"


def run_job(
    markdown_path: Path,
    config: JobConfig,
    *,
    elevenlabs_key: str,
    openai_key: str | None = None,
    jobs_root: Path = Path("jobs"),
    output_copy: Path | None = DEFAULT_OUTPUT_COPY,
    on_stage: Callable[[str], None] = lambda stage: None,
) -> dict:
    """완료된 job의 QC 리포트를 돌려준다. 예외가 나면 status를 failed로 남기고 다시 던진다."""
    render.ensure_remotion_available()
    render.ensure_ffmpeg_available()
    markdown = markdown_path.read_text(encoding="utf-8-sig")
    today = date.today()
    job_id = new_job_id(today)
    job_dir = jobs_root.resolve() / job_id
    for name in JOB_DIRS:
        (job_dir / name).mkdir(parents=True)
    state.create(
        job_dir, job_id, config=config.model_dump(), markdown_input=str(markdown_path.resolve()), engine=config.engine
    )
    on_stage(f"created {job_id}")
    try:
        return _run(
            markdown, config, job_id, job_dir, today, elevenlabs_key, openai_key, output_copy, on_stage
        )
    except BaseException as exc:
        if state.load(job_dir)["status"] not in state.TERMINAL:
            state.advance(job_dir, "failed", error=f"{type(exc).__name__}: {exc}")
        raise


def _run(
    markdown: str, config: JobConfig, job_id: str, job_dir: Path, today: date,
    elevenlabs_key: str, openai_key: str | None, output_copy: Path | None, on_stage: Callable[[str], None],
) -> dict:  # fmt: skip
    logs = job_dir / "logs"
    audio_path = job_dir / "audio" / "narration.mp3"
    words_path = job_dir / "transcripts" / "words.json"

    def advance(status: str, **fields) -> None:
        state.advance(job_dir, status, **fields)
        on_stage(status)

    # [1] 대본
    (job_dir / "inputs" / "source.md").write_text(markdown, encoding="utf-8")
    cuts = storyboard.parse_storyboard(markdown)
    if cuts:
        write_json(job_dir / "inputs" / "storyboard.json", [c.model_dump() for c in cuts])
        script = storyboard.to_script(cuts)
    else:
        script = script_engine.generate_script(markdown, api_key=openai_key, model=config.model, logs_dir=logs)
        if openai_key and script.plan["engine"] != "openai":
            write_json(logs / "fallback.json", script.plan)
    if not script.content:
        raise ValueError("마크다운에서 내레이션으로 쓸 문장을 찾지 못함")
    if not script_engine._looks_korean(script.content):
        raise ValueError("한국어 입력만 지원함 (v1)")
    if config.show_opening:
        script.opening = opening.spoken_opening(today)
    tts_input = tts_text.prepare_tts_text(script.full_text)
    (job_dir / "inputs" / "script.md").write_text(script.full_text, encoding="utf-8")
    write_json(
        job_dir / "inputs" / "script.json",
        {**script.model_dump(), "full_text": script.full_text, "show_outro": config.show_outro, "tts_chars": len(tts_input)},
    )
    advance("script_generated", script_chars=len(script.full_text), script_engine=script.plan["engine"])

    # [2] 음성
    (logs / "tts_input.txt").write_text(tts_input, encoding="utf-8")
    voice.synthesize(
        tts_input, audio_path, api_key=elevenlabs_key, voice_id=config.voice_id, speed=config.voice_speed, logs_dir=logs
    )
    audio_ms = render.get_audio_duration_ms(audio_path)
    advance("voice_generated", audio_duration_ms=audio_ms)

    # [3] 전사, [4] 숫자·약어 표기 복원
    doc = transcript.transcribe(
        audio_path, api_key=elevenlabs_key, language=config.language, audio_duration_ms=audio_ms, logs_dir=logs
    )
    doc = numeric_display.apply_numeric_display_overrides(doc, script.full_text)
    write_json(words_path, doc.model_dump())
    advance("transcribed")

    # [5] cue planning
    first_word = opening.find_opening_words(doc) if config.show_opening else 0
    if first_word >= len(doc.words):
        raise ValueError("오프닝 뒤에 전사된 내용이 없음 — logs/scribe_raw.json 확인")
    opening_ms = doc.words[first_word].start if first_word else 0
    owners = storyboard.map_words_to_cuts(cuts, doc, first_word) if cuts else None
    segments = caption_plan.build_segments(
        doc, chunk_size=config.chunk_size, first_word=first_word, cut_owners=owners
    )
    segment_docs = [s.model_dump() for s in segments]
    write_json(job_dir / "edit" / "caption_segments.json", segment_docs)
    if cuts:
        write_json(job_dir / "edit" / "storyboard_segments.json", segment_docs)
    cues, visual_mode = _plan_visuals(segments, cuts, doc, config, job_id, job_dir, openai_key, on_stage)
    cards = data_extract.plan_number_cards(segments, doc)
    logos = company_logo.plan_logo_cues(segments, doc.audio_duration_ms, render.PROJECT_ROOT / "company")
    if cards:
        write_json(job_dir / "edit" / "number_cards.json", cards)
    if logos:
        write_json(job_dir / "edit" / "company_logo_cues.json", logos)

    # [6] Remotion 입력 확정
    header_logo = render.stage_assets(
        job_id, audio_path, words_path, {c["emoticonFileName"] for c in cues} | {c["fileName"] for c in logos}
    )
    props = {
        "audioFileName": f"jobs/{job_id}/narration.mp3",
        "wordsFileName": f"jobs/{job_id}/words.json",
        "headerLogoFileName": header_logo,
        "headerDate": f"{today:%Y.%m.%d}",
        "bgColor": "#" + config.bg_color.removeprefix("0x").removeprefix("#").upper(),
        "chunkSize": config.chunk_size,
        "emoticonCues": cues,
        "captionSegments": segment_docs,
        "companyLogoCues": logos,
        "numberCards": cards,
        "highlightKeywords": emoticon_map.all_highlight_keywords(),
        "openingText": opening.visual_opening(today),
        "openingDurationMs": opening_ms,
        "showOpening": config.show_opening and opening_ms > 0,
        "ctaText": CTA_TEXT[config.language],
        "showOutro": config.show_outro,
        "durationInFrames": ms_to_frames(audio_ms),
    }
    write_json(render.PUBLIC_DIR / "jobs" / job_id / "props.json", props)
    advance("subtitled", visual_mode=visual_mode)

    # [7] 렌더, [8] 배포용 사본
    final_path = job_dir / "edit" / "final.mp4"
    render.render_remotion(job_id, props, final_path, logs / "remotion.log")
    shutil.copy2(final_path, job_dir / "output" / "ret.mp4")
    if output_copy:
        output_copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(final_path, output_copy)
    advance("final_rendered")

    # [9] QC
    report = qc.run_qc(
        job_id=job_id, job_dir=job_dir, final_path=final_path, audio_path=audio_path, words=doc,
        script=script, source_chars=len(markdown), tts_chars=len(tts_input), visual_mode=visual_mode,
    )  # fmt: skip
    advance(
        "qc_passed" if report["passed"] else "qc_failed",
        qc_report=str(job_dir / "qc_report.json"),
        qc_passed=report["passed"],
    )
    return report


def _plan_visuals(
    segments: list[caption_plan.Segment], cuts: list[storyboard.Cut], doc: WordsDoc, config: JobConfig,
    job_id: str, job_dir: Path, openai_key: str | None, on_stage: Callable[[str], None],
) -> tuple[list[dict], str]:  # fmt: skip
    audio_ms, logs = doc.audio_duration_ms, job_dir / "logs"
    if config.visual_mode == "photo":
        on_stage("photo_generating")
        try:
            cues = photo_engine.plan_photo_cues(
                segments,
                audio_ms,
                job_id=job_id,
                photos_dir=render.PUBLIC_DIR / "jobs" / job_id / "photos",
                api_key=openai_key or "",
                model=config.model,
                logs_dir=logs,
                hints=[cuts[s.cut].image_prompt for s in segments] if cuts else None,
            )
            write_json(job_dir / "edit" / "photo_cues.json", cues)
            on_stage("photos_generated")
            return cues, "photo"
        except photo_engine.PhotoEngineError as exc:
            write_json(
                logs / "photo_fallback.json",
                {"reason": str(exc), "at": datetime.now().astimezone().isoformat(timespec="seconds")},
            )
            on_stage("photo_fallback")
    cues = emoticon_map.plan_cues(
        segments,
        audio_ms,
        emoticon_map.load_assets(render.emoticon_source_dir()),
        [cuts[s.cut].direction for s in segments] if cuts else None,
    )
    write_json(job_dir / "edit" / "emoticon_cues.json", cues)
    return cues, "emoticon"
