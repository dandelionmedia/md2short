from pathlib import Path

from md2short import data_extract, emoticon_map, storyboard
from md2short.caption_plan import build_segments, display_spans
from md2short.schema import CaptionWord
from md2short.script import strip_markdown
from tests.test_text import make_doc

ROOT = Path(__file__).resolve().parent.parent



def test_segments_split_on_sentence_gap_and_cap():
    doc = make_doc("하나 둘. 셋 넷 다섯 여섯 일곱")
    doc.words[4] = CaptionWord(text="다섯", start=doc.words[3].end + 700, end=doc.words[3].end + 800)
    assert [s.text for s in build_segments(doc, chunk_size=14)] == ["하나 둘.", "셋 넷", "다섯 여섯 일곱"]
    assert [s.text for s in build_segments(make_doc("가 나 다 라 마"), chunk_size=4)] == ["가 나", "다 라 마"]


def test_display_spans_cover_until_audio_end():
    doc = make_doc("하나. 둘. 셋.")
    spans = display_spans(build_segments(doc, chunk_size=14), 5000)
    assert all(a[0] + a[1] == b[0] for a, b in zip(spans, spans[1:]))
    assert sum(spans[-1]) == 5000


def test_sample_emoticons_match_content():
    assets = emoticon_map.load_assets(ROOT / "emoticom")
    doc = make_doc(" ".join(strip_markdown((ROOT / "sample.md").read_text(encoding="utf-8"))))
    segments = build_segments(doc, chunk_size=14)
    cues = emoticon_map.plan_cues(segments, doc.audio_duration_ms, assets)
    chosen = {s.text[:4]: int(c["emoticonFileName"].split("/")[1][:2]) for s, c in zip(segments, cues)}
    assert chosen["5주 연"] == 30
    assert chosen["애플, "] == 25
    assert chosen["샌디스크"] == 26
    assert chosen["오라클이"] == 27
    assert chosen["로블록스"] == 28
    # 원문에 없는 '사상 최고치' 그림을 쓰지 않는다.
    assert 46 not in chosen.values()


def test_every_png_has_rules():
    assert set(emoticon_map.load_assets(ROOT / "emoticom")) == set(emoticon_map.EMOTICON_KEYWORDS)


def test_number_cards_use_word_timing():
    doc = make_doc("애플, 호실적으로 3.2% 상승했습니다. 다우는 소폭 하락했습니다. 로블록스, 18% 급락했습니다.", step=600)
    cards = data_extract.plan_number_cards(build_segments(doc, chunk_size=14), doc)
    assert [(c["label"], c["value"], c["direction"]) for c in cards] == [
        ("애플", "3.2%", "up"),
        ("로블록스", "18%", "down"),
    ]
    assert cards[0]["startMs"] == doc.words[2].start
    assert cards[1]["startMs"] == doc.words[8].start


def test_index_level_card():
    doc = make_doc("S&P 500 종가 7,230 기록했습니다.")
    (card,) = data_extract.plan_number_cards(build_segments(doc, chunk_size=14), doc)
    assert (card["label"], card["value"], card["direction"]) == ("S&P 500", "7,230", "neutral")


def test_index_percent_card_keeps_decimals():
    for text in ("나스닥은 0.94% 상승했습니다.", "나스닥 0.94% 상승했습니다."):
        doc = make_doc(text)
        cards = data_extract.plan_number_cards(build_segments(doc, chunk_size=14), doc)
        assert [(c["label"], c["value"]) for c in cards] == [("나스닥", "0.94%")]


STORYBOARD = """# 제목
### 1컷
- **자막**: 증시가 올랐습니다. 5주 연속입니다.
- **화면 연출**: 급등 로켓
- **이미지 프롬프트**: rocket

### 2컷
자막: 애플이 3% 올랐습니다.
화면 연출: 폭락
"""


def test_storyboard_uses_only_subtitles_and_maps_cuts():
    cuts = storyboard.parse_storyboard(STORYBOARD)
    script = storyboard.to_script(cuts)
    assert script.content == "증시가 올랐습니다. 5주 연속입니다.\n애플이 3% 올랐습니다."
    assert (cuts[0].direction, cuts[0].image_prompt) == ("급등 로켓", "rocket")
    doc = make_doc("오프닝. 증시가 올랐습니다. 5주 연속입니다. 애플이 3% 올랐습니다.")
    owners = storyboard.map_words_to_cuts(cuts, doc, 1)
    segments = build_segments(doc, chunk_size=14, first_word=1, cut_owners=owners)
    assert [(s.cut, s.text) for s in segments] == [
        (0, "증시가 올랐습니다. 5주 연속입니다."),
        (1, "애플이 3% 올랐습니다."),
    ]
    assert storyboard.parse_storyboard("일반 본문") == []
