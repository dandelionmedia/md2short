"""TTS 전용 입력 보정. 화면 표시용 대본은 건드리지 않는다."""

import re

from .korean import to_spoken


def prepare_tts_text(script_text: str) -> str:
    lines = []
    for line in script_text.splitlines():
        line = re.sub(r"[\"'‘’“”「」『』]", "", line).strip()
        if not line:
            continue
        line = re.sub(r"\s*(?:…|\.{2,})", ".", line)
        line = re.sub(r"\s*[;—·]\s*", ", ", line)
        if line[-1] not in ".!?":
            line = line.rstrip(",:") + "."
        lines.append(re.sub(r"\s+", " ", to_spoken(line)))
    return " ".join(lines)
