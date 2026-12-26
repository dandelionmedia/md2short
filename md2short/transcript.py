from pathlib import Path

from ._retry import post_with_retry
from .jsonio import write_json
from .schema import SCRIBE_LANG, CaptionWord, WordsDoc
from .timing import seconds_to_ms

SCRIBE_MODEL = "scribe_v1"


def parse_scribe(raw: dict, audio_duration_ms: int) -> WordsDoc:
    words = [
        CaptionWord(text=w["text"].strip(), start=seconds_to_ms(w["start"]), end=seconds_to_ms(w["end"]))
        for w in raw.get("words", [])
        if w.get("type", "word") == "word" and w["text"].strip()
    ]
    if not words:
        raise ValueError("Scribe 결과에 단어가 없음 — logs/scribe_raw.json 확인")
    return WordsDoc(
        language_code=raw.get("language_code", "kor"),
        audio_duration_ms=audio_duration_ms,
        text=raw.get("text", ""),
        words=words,
    )


def transcribe(audio_path: Path, *, api_key: str, language: str, audio_duration_ms: int, logs_dir: Path) -> WordsDoc:
    response = post_with_retry(
        "ElevenLabs Scribe",
        "https://api.elevenlabs.io/v1/speech-to-text",
        timeout=300.0,
        headers={"xi-api-key": api_key},
        data={
            "model_id": SCRIBE_MODEL,
            "language_code": SCRIBE_LANG[language],
            "timestamps_granularity": "word",
            "tag_audio_events": "false",
        },
        files={"file": (audio_path.name, audio_path.read_bytes(), "audio/mpeg")},
    )
    raw = response.json()
    write_json(logs_dir / "scribe_raw.json", raw)
    return parse_scribe(raw, audio_duration_ms)
