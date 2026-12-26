from pathlib import Path

from ._retry import post_with_retry
from .jsonio import write_json

TTS_MODEL = "eleven_multilingual_v2"
OUTPUT_FORMAT = "mp3_44100_128"


def synthesize(text: str, out_path: Path, *, api_key: str, voice_id: str, speed: float, logs_dir: Path) -> None:
    response = post_with_retry(
        "ElevenLabs TTS",
        f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
        timeout=300.0,
        params={"output_format": OUTPUT_FORMAT},
        headers={"xi-api-key": api_key},
        json={"text": text, "model_id": TTS_MODEL, "voice_settings": {"speed": speed}},
    )
    out_path.write_bytes(response.content)
    write_json(
        logs_dir / "tts_response.json",
        {
            "model": TTS_MODEL,
            "voice_id": voice_id,
            "chars": len(text),
            "bytes": len(response.content),
            "request_id": response.headers.get("request-id"),
            "character_cost": response.headers.get("character-cost"),
        },
    )
