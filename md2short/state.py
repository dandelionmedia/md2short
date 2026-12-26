"""jobs/<job_id>/status.json 기반 상태 머신."""

from datetime import datetime, timezone
from pathlib import Path

from .jsonio import read_json, write_json

TRANSITIONS = {
    "created": {"script_generated"},
    "script_generated": {"voice_generated"},
    "voice_generated": {"transcribed"},
    "transcribed": {"subtitled"},
    "subtitled": {"final_rendered"},
    "final_rendered": {"qc_passed", "qc_failed"},
}
TERMINAL = {"qc_passed", "qc_failed", "failed"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_transition(current: str, new: str) -> None:
    allowed = TRANSITIONS.get(current, set())
    if current not in TERMINAL:
        allowed = allowed | {"failed"}
    if new not in allowed:
        raise ValueError(f"허용되지 않은 상태 전이: {current} → {new}")


def create(job_dir: Path, job_id: str, **fields) -> None:
    now = _now()
    write_json(
        job_dir / "status.json",
        {"status": "created", "job_id": job_id, "started_at": now, **fields, "updated_at": now},
    )


def load(job_dir: Path) -> dict:
    return read_json(job_dir / "status.json")


def advance(job_dir: Path, new: str, **fields) -> None:
    doc = load(job_dir)
    validate_transition(doc["status"], new)
    doc.update(fields, status=new, updated_at=_now())
    write_json(job_dir / "status.json", doc)
