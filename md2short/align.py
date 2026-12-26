"""대본 토큰 ↔ words.json 단어의 단조 정렬. 시간은 만들지 않고 단어 index만 돌려준다."""

from difflib import SequenceMatcher

from .korean import canonical


def _flatten(items: list[str]) -> tuple[str, list[int]]:
    chars, owner = [], []
    for i, item in enumerate(items):
        text = canonical(item)
        chars.append(text)
        owner.extend([i] * len(text))
    return "".join(chars), owner


def align(tokens: list[str], words: list[str]) -> list[dict[int, int]]:
    """토큰별 {단어 index: 일치 글자 수}."""
    a, a_owner = _flatten(tokens)
    b, b_owner = _flatten(words)
    hits: list[dict[int, int]] = [{} for _ in tokens]
    for block in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(block.size):
            token, word = a_owner[block.a + k], b_owner[block.b + k]
            hits[token][word] = hits[token].get(word, 0) + 1
    return hits


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, canonical(a), canonical(b), autojunk=False).ratio()
