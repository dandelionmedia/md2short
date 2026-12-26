"""words.json → 자막 segment. 자막·비주얼 cue가 이 boundary를 공유한다."""

import math

from pydantic import BaseModel

from .schema import WordsDoc

SENTENCE_END = ".!?。！？…"
GAP_MS = 600


class Segment(BaseModel):
    startWord: int
    endWord: int  # exclusive
    startMs: int
    endMs: int
    text: str
    cut: int | None = None


def _split_evenly(start: int, end: int, cap: int) -> list[tuple[int, int]]:
    """상한을 넘는 구간을 비슷한 길이로 나눈다 (한 단어짜리 꼬리 방지)."""
    parts = math.ceil((end - start) / cap)
    edges = [start + round((end - start) * i / parts) for i in range(parts + 1)]
    return list(zip(edges, edges[1:]))


def build_segments(
    doc: WordsDoc, *, chunk_size: int, first_word: int = 0, cut_owners: list[int] | None = None
) -> list[Segment]:
    words = doc.words
    spans, start = [], first_word
    for i in range(first_word, len(words)):
        if i + 1 == len(words):
            boundary = True
        elif cut_owners is not None:
            boundary = cut_owners[i + 1 - first_word] != cut_owners[i - first_word]
        else:
            boundary = words[i].text[-1] in SENTENCE_END or words[i + 1].start - words[i].end >= GAP_MS
        if boundary:
            spans.extend(_split_evenly(start, i + 1, chunk_size))
            start = i + 1
    return [
        Segment(
            startWord=s,
            endWord=e,
            startMs=words[s].start,
            endMs=words[e - 1].end,
            text=" ".join(w.text for w in words[s:e]),
            cut=cut_owners[s - first_word] if cut_owners is not None else None,
        )
        for s, e in spans
    ]


def display_spans(segments: list[Segment], audio_ms: int) -> list[tuple[int, int]]:
    """비주얼이 비지 않도록 segment 시작부터 다음 segment 시작까지를 (start, duration)으로 돌려준다."""
    ends = [s.startMs for s in segments[1:]] + [audio_ms]
    return [(s.startMs, max(1, end - s.startMs)) for s, end in zip(segments, ends)]
