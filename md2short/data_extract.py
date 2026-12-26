"""대본의 수치 → NumberCard cue. 표시 시각은 words.json의 해당 단어 시작 시각이다."""

import re

from .caption_plan import Segment
from .korean import NUMBER
from .schema import WordsDoc

MAX_CARDS = 6
COOLDOWN_MS = 2500
DURATION_MS = 1800
MIN_DURATION_MS = 900

_INDEX = r"코스피|코스닥|S&P\s?500|나스닥|다우|니케이|항셍"
_VALUE_RE = re.compile(
    rf"[+\-−]?(?:{NUMBER})\s?(?:%\s?(?:p|포인트)?|퍼센트|프로(?!\S*[젝그필])|포인트|p(?![A-Za-z])|(?:천|백|십)?[조억만]\s?(?:원|달러))"
)
_INDEX_VALUE_RE = re.compile(rf"({_INDEX})(?:은|는|이|가)?\s+(?:종가\s+)?({NUMBER})(?!\d|[.,]\d|\s?[%주월년일])")
_UP = "상승|급등|폭등|올랐|오른|반등|증가|강세"
_DOWN = "하락|급락|폭락|내렸|내린|떨어|감소|약세"


def _direction(text: str) -> str:
    match = re.search(rf"({_UP})|({_DOWN})", text)
    return "neutral" if not match else "up" if match[1] else "down"


def _label(before: str) -> str:
    if indexes := re.findall(_INDEX, before):
        return indexes[-1]
    match = re.match(r"([가-힣A-Za-z&]{2,10}?)(?:,|(?:은|는|이|가)\s)", before)
    return match[1] if match else ""


def plan_number_cards(segments: list[Segment], doc: WordsDoc) -> list[dict]:
    cards = []
    for segment in segments:
        text = segment.text
        found = [(m.start(), _label(text[: m.start()]), m[0]) for m in _VALUE_RE.finditer(text)]
        found += [(m.start(2), m[1], m[2]) for m in _INDEX_VALUE_RE.finditer(text)]
        for position, label, value in sorted(found):
            # segment.text는 단어를 공백 하나로 이은 것이므로 문자 위치에서 단어를 되짚을 수 있다.
            offset, word = 0, segment.startWord
            while offset + len(doc.words[word].text) <= position:
                offset += len(doc.words[word].text) + 1
                word += 1
            start = doc.words[word].start
            if cards and start - cards[-1]["startMs"] < COOLDOWN_MS:
                continue
            duration = max(MIN_DURATION_MS, min(DURATION_MS, segment.endMs - start))
            duration = max(1, min(duration, doc.audio_duration_ms - start))
            cards.append(
                {
                    "label": label,
                    "value": value.strip(),
                    "direction": _direction(text[position + len(value) :]),
                    "startMs": start,
                    "durationMs": duration,
                }
            )
    return cards[:MAX_CARDS]
