"""`### N컷` 스토리보드 입력 파싱과 컷 ↔ words.json 매핑."""

import re

from pydantic import BaseModel

from .align import align
from .schema import Script, WordsDoc
from .script import strip_markdown

_CUT_RE = re.compile(r"^#{2,4}\s*(\d+)\s*컷[^\n]*$", re.M)
_FIELD_RE = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:\*\*)?\s*(자막|화면\s*연출|이미지\s*프롬프트)\s*(?:\*\*)?\s*[:：]\s*(?:\*\*)?\s*(.*)$"
)


class Cut(BaseModel):
    number: int
    subtitle: str
    direction: str = ""
    image_prompt: str = ""


def parse_storyboard(markdown: str) -> list[Cut]:
    """스토리보드가 아니면 빈 리스트."""
    cuts = []
    matches = list(_CUT_RE.finditer(markdown))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown)
        fields: dict[str, list[str]] = {}
        current = None
        for line in markdown[match.end() : end].splitlines():
            if field := _FIELD_RE.match(line):
                current = fields.setdefault(re.sub(r"\s", "", field[1]), [])
                current.append(field[2])
            elif re.match(r"\s*(#|---)", line):
                current = None
            elif current is not None:
                current.append(line)
        subtitle = " ".join(strip_markdown("\n".join(fields.get("자막", []))))
        if subtitle:
            cuts.append(
                Cut(
                    number=int(match[1]),
                    subtitle=subtitle,
                    direction=" ".join(fields.get("화면연출", [])).strip(),
                    image_prompt=" ".join(fields.get("이미지프롬프트", [])).strip(),
                )
            )
    return cuts


def to_script(cuts: list[Cut]) -> Script:
    return Script(
        hook=cuts[0].subtitle,
        body="\n".join(c.subtitle for c in cuts[1:]),
        plan={"engine": "storyboard", "cuts": len(cuts), "fallback_reason": None},
    )


def map_words_to_cuts(cuts: list[Cut], doc: WordsDoc, first_word: int) -> list[int]:
    """first_word 이후 각 단어가 속한 컷 index (단조 증가)."""
    texts = [w.text for w in doc.words[first_word:]]
    votes: list[dict[int, int]] = [{} for _ in texts]
    for cut, hits in enumerate(align([c.subtitle for c in cuts], texts)):
        for word, count in hits.items():
            votes[word][cut] = count
    owners, current = [], 0
    for vote in votes:
        if vote:
            current = max(current, max(vote, key=lambda c: vote[c]))
        owners.append(current)
    return owners
