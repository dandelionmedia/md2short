"""company/ 폴더에 `회사명.png`가 있으면 자막에 회사명이 나올 때 로고 cue를 만든다."""

from pathlib import Path

from .caption_plan import Segment, display_spans


def plan_logo_cues(segments: list[Segment], audio_ms: int, company_dir: Path) -> list[dict]:
    if not company_dir.is_dir():
        return []
    logos = [p for p in sorted(company_dir.iterdir()) if p.suffix.lower() in {".png", ".jpg", ".webp"}]
    cues = []
    for segment, (start, duration) in zip(segments, display_spans(segments, audio_ms)):
        logo = next((p for p in logos if p.stem in segment.text), None)
        if logo:
            cues.append({"fileName": f"company/{logo.name}", "startMs": start, "durationMs": duration})
    return cues
