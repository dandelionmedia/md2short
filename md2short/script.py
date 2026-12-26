"""마크다운 → 평문 추출 (API 없이 동작하는 fallback)."""

import re


def strip_markdown(markdown: str) -> list[str]:
    """화면·내레이션에 쓸 문장을 줄 단위로 돌려준다."""
    text = markdown.lstrip("\ufeff")
    text = re.sub(r"\A---\r?\n.*?\r?\n---\r?\n", "", text, flags=re.S)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"^(```|~~~).*?^\1[^\n]*$", "", text, flags=re.S | re.M)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"</?[A-Za-z][^>]*>", "", text)
    lines = []
    for line in text.splitlines():
        if re.fullmatch(r"\s*(?:[-*_]\s*){3,}", line) or re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", line):
            continue
        line = re.sub(r"^\s*(?:>\s*)*(?:#{1,6}\s+|[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)?", "", line)
        if line.strip().startswith("|"):
            line = ", ".join(c.strip() for c in line.strip().strip("|").split("|") if c.strip())
        line = re.sub(r"(\*\*|__|~~|`)(.+?)\1", r"\2", line)
        line = re.sub(r"(?<!\w)([*_])(\S.*?)\1(?!\w)", r"\2", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line if line[-1] in ".!?…" else line.rstrip(",:") + ".")
    return lines
