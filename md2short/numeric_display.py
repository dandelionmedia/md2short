"""Scribe가 발음대로 적은 숫자·약어를 대본 표기로 되돌린다. timing은 Scribe 값을 유지한다."""

import re

from .align import align, similarity
from .schema import CaptionWord, WordsDoc

ACRONYM_MATCH_THRESHOLD = 0.86
NUMBER_MATCH_THRESHOLD = 0.84

_TOKEN_RE = re.compile(r"S&P\s?\d\S*|\S+")
_QUOTES_RE = re.compile(r"[\"'‘’“”「」『』]")


def script_tokens(text: str) -> list[str]:
    tokens = (_QUOTES_RE.sub("", t) for t in _TOKEN_RE.findall(text))
    return [t for t in tokens if t]


def _threshold(token: str) -> float | None:
    if re.search(r"[A-Z]{2,}|S&P", token):
        return ACRONYM_MATCH_THRESHOLD
    return NUMBER_MATCH_THRESHOLD if re.search(r"\d", token) else None


def apply_numeric_display_overrides(doc: WordsDoc, script_text: str) -> WordsDoc:
    tokens = script_tokens(script_text)
    texts = [w.text for w in doc.words]
    replacements: dict[int, tuple[int, str]] = {}  # 시작 index → (끝 index, 표시 텍스트)
    cursor = 0
    for token, hits in zip(tokens, align(tokens, texts)):
        threshold = _threshold(token)
        if threshold is None or not hits:
            continue
        lo, hi = min(hits), max(hits)
        candidates = [
            (similarity(token, " ".join(texts[s : e + 1])), -(e - s), s, e)
            for s in range(max(cursor, lo - 1), hi + 1)
            for e in range(s, min(len(texts), hi + 2))
        ]
        if not candidates:
            continue
        score, _, start, end = max(candidates)
        if score < threshold:
            continue
        tail = texts[end][-1]
        display = token + tail if tail in ".!?" and token[-1] not in ".!?," else token
        replacements[start] = (end, display)
        cursor = end + 1

    words, i = [], 0
    while i < len(doc.words):
        end, display = replacements.get(i, (i, doc.words[i].text))
        words.append(CaptionWord(text=display, start=doc.words[i].start, end=doc.words[end].end))
        i = end + 1
    return doc.model_copy(update={"words": words, "text": " ".join(w.text for w in words)})
