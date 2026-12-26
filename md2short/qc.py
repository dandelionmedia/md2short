from pathlib import Path

from .jsonio import write_json
from .render import get_duration_ms
from .schema import Script, WordsDoc

TAIL_TOLERANCE_MS = 1000
RENDER_TOLERANCE_MS = 100

ELEVENLABS_TTS_PER_1K_CHARS = 0.30
ELEVENLABS_STT_PER_HOUR = 0.40
# 모델별 단가표가 아닌 고정 근사값 (USD / 1M tokens). 실제 청구액은 OpenAI 청구서 기준.
OPENAI_INPUT_PER_1M = 5.0
OPENAI_OUTPUT_PER_1M = 30.0
CHARS_PER_TOKEN = 4


def estimate_cost(*, tts_chars: int, audio_ms: int, llm_in_chars: int, llm_out_chars: int) -> dict:
    cost = {
        "elevenlabs_tts": tts_chars / 1000 * ELEVENLABS_TTS_PER_1K_CHARS,
        "elevenlabs_stt": audio_ms / 3_600_000 * ELEVENLABS_STT_PER_HOUR,
        "openai_text": (llm_in_chars * OPENAI_INPUT_PER_1M + llm_out_chars * OPENAI_OUTPUT_PER_1M)
        / CHARS_PER_TOKEN
        / 1_000_000,
    }
    cost["total"] = sum(cost.values())
    return {k: round(v, 5) for k, v in cost.items()}


def _check(name: str, actual: int, expected: int, tolerance: int) -> dict:
    delta = actual - expected
    return {"name": name, "delta_ms": delta, "tolerance_ms": tolerance, "passed": abs(delta) <= tolerance}


def _check_word_order(words: WordsDoc, audio_ms: int) -> dict:
    """단어 시각이 뒤로 가거나 오디오 밖으로 나간 최대 폭. tail 검사만으로는 중간 단어의 오류를 못 잡는다."""
    starts = [w.start for w in words.words]
    backwards = max((a - b for a, b in zip(starts, starts[1:])), default=0)
    overflow = max(starts) - audio_ms
    return _check("word_timing_within_audio", max(0, backwards, overflow), 0, 0)


def run_qc(
    *, job_id: str, job_dir: Path, final_path: Path, audio_path: Path, words: WordsDoc,
    script: Script, source_chars: int, tts_chars: int, visual_mode: str,
) -> dict:  # fmt: skip
    audio_ms, final_ms = get_duration_ms(audio_path), get_duration_ms(final_path)
    checks = [
        _check("sync_last_word_vs_audio", words.words[-1].end, audio_ms, TAIL_TOLERANCE_MS),
        _check("final_mp4_vs_audio", final_ms, audio_ms, RENDER_TOLERANCE_MS),
    ]
    checks.append(_check_word_order(words, audio_ms))
    used_llm = script.plan.get("engine") == "openai"
    report = {
        "job_id": job_id,
        "passed": all(c["passed"] for c in checks),
        "checks": checks,
        "durations_ms": {"audio": audio_ms, "last_word_end": words.words[-1].end, "final_mp4": final_ms},
        "duration_policy": {"source": "tts_audio_duration"},
        "script_engine": script.plan,
        "visual_mode": visual_mode,
        "cost_estimate_usd": estimate_cost(
            tts_chars=tts_chars,
            audio_ms=audio_ms,
            llm_in_chars=source_chars if used_llm else 0,
            llm_out_chars=len(script.content) if used_llm else 0,
        ),
        "cost_note": "근사치. photo 모드 이미지 생성 비용은 포함하지 않음",
    }
    write_json(job_dir / "qc_report.json", report)
    return report
