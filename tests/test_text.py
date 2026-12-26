from datetime import date

import pytest

from md2short import opening
from md2short.korean import canonical, sino, to_spoken
from md2short.numeric_display import apply_numeric_display_overrides
from md2short.schema import CaptionWord, WordsDoc
from md2short.script import strip_markdown
from md2short.tts_text import prepare_tts_text


def make_doc(text: str, step: int = 400) -> WordsDoc:
    words = [CaptionWord(text=t, start=i * step, end=(i + 1) * step - 50) for i, t in enumerate(text.split())]
    return WordsDoc(audio_duration_ms=len(words) * step, text=text, words=words)


@pytest.mark.parametrize(
    ("n", "expected"),
    [(0, "영"), (10, "십"), (1950, "천구백오십"), (7230, "칠천이백삼십"), (10000, "만"), (10**8, "일억"), (120_000, "십이만")],
)
def test_sino(n, expected):
    assert sino(n) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("S&P 500 종가 7,230", "에스앤피 오백 종가 칠천이백삼십"),
        ("0.94% 상승", "영점구사 퍼센트 상승"),
        ("6월과 10월, 16월", "유월과 시월, 십육월"),
        ("5주 연속", "오주 연속"),
        ("3개 기업, 3개월", "세개 기업, 삼개월"),
        ("AI 시장", "에이아이 시장"),
        ("3~4% 하락", "삼에서 사 퍼센트 하락"),
        ("$1.5억 투자", "일점오억달러 투자"),
        ("-3.2% 기록", "마이너스 삼점이 퍼센트 기록"),
    ],
)
def test_to_spoken(text, expected):
    assert to_spoken(text) == expected


def test_canonical_treats_digits_and_hangul_the_same():
    assert canonical("에센피 오백") == canonical("S&P 500")
    assert canonical("7,230") == canonical("칠천 이백삼십")


def test_tts_text_flattens_quotes_and_missing_punctuation():
    assert prepare_tts_text("핵심은 ‘5주’입니다\n끝…") == "핵심은 오주입니다. 끝."


def test_strip_markdown():
    source = "---\ntitle: x\n---\n# 제목\n- **굵게** [링크](http://a.b)\n\n```py\ncode\n```\n---\n1. 하나.\n| 가 | 나 |\n|---|---|\n"
    assert strip_markdown(source) == ["제목.", "굵게 링크.", "하나.", "가, 나."]


def test_numeric_display_restores_source_notation_and_keeps_timing():
    doc = make_doc("에센피 오백 종가 칠천 이백삼십 기록했습니다. 나스닥은 영점구사 퍼센트 상승했습니다.")
    fixed = apply_numeric_display_overrides(doc, "S&P 500 종가 7,230 기록했습니다.\n나스닥은 0.94% 상승했습니다.")
    assert fixed.text == "S&P 500 종가 7,230 기록했습니다. 나스닥은 0.94% 상승했습니다."
    assert (fixed.words[0].start, fixed.words[0].end) == (doc.words[0].start, doc.words[1].end)
    assert fixed.words[-1] == doc.words[-1]


def test_numeric_display_handles_repeats_and_ignores_missing_tokens():
    doc = make_doc("오주 연속 상승 그리고 오주 연속 입니다.")
    fixed = apply_numeric_display_overrides(doc, "5주 연속 상승 그리고 9,999억 5주 연속 입니다.")
    assert fixed.text == "5주 연속 상승 그리고 5주 연속 입니다."


def test_opening_is_found_in_transcript():
    assert opening.spoken_opening(date(2026, 5, 2)) == "5월 2일 데이브리핑입니다."
    assert opening.visual_opening(date(2026, 5, 2)) == "26년 5월 2일\n데이브리핑"
    assert opening.find_opening_words(make_doc("5월 2일 데이 브리핑입니다. 본문")) == 4
    assert opening.find_opening_words(make_doc("본문만 있음")) == 0
