"""호랑이 PNG 키워드 사전과 deterministic cue planner.

규칙 하나는 '모두 등장해야 하는 단어' 묶음이다. 그림 안에 구체적 사실이 적힌 PNG는
그 사실을 이루는 단어를 전부 요구해, 원문에 없는 주장이 화면에 나오지 않게 한다.
"""

import re
from pathlib import Path

from .caption_plan import Segment, display_spans

EMOTICON_KEYWORDS: dict[int, list[tuple[str, ...]]] = {
    1: [("리포트",), ("보고서",), ("발표",), ("종가",)],
    2: [("감소",), ("부담",), ("우려",), ("악화",), ("혼란",), ("부진",)],
    3: [("좋은",), ("성과",), ("호재",), ("긍정",), ("개선",), ("성공",)],
    4: [("하락",), ("약세",), ("손실",), ("내렸",), ("떨어",)],
    5: [("분석",), ("차트",), ("지표",), ("핵심",), ("신호",), ("데이터",)],
    6: [("관망",), ("보합",), ("횡보",), ("변동 없",)],
    7: [("승인",), ("합류",), ("체결",), ("확정",), ("통과",), ("허가",)],
    8: [("전량", "매도"), ("투매",)],
    9: [("상승",), ("강세",), ("올랐",), ("반등",), ("오름",)],
    10: [("고민",), ("매수", "매도"), ("선택",)],
    11: [("물타기",), ("저가", "매수"), ("하락", "매수")],
    12: [("공부",), ("리서치",), ("연구",), ("정리",)],
    13: [("의문",), ("이례적",), ("황당",), ("당황",)],
    14: [("상장폐지",), ("상폐",)],
    15: [("존버",), ("버티",), ("장기", "보유")],
    16: [("손절",)],
    17: [("익절",), ("차익", "실현")],
    18: [("테마주",)],
    19: [("FOMO",), ("추격", "매수")],
    20: [("깜짝", "성장"), ("호실적",), ("실적", "호조"), ("실적", "상회"), ("어닝", "서프라이즈")],
    21: [("소비", "심리", "추락"), ("소비", "심리", "하락"), ("소비", "심리", "악화")],
    22: [("유가", "비상")],
    23: [("총파업",)],
    24: [("연준", "혼돈"), ("연준", "불확실"), ("금리", "불확실")],
    25: [("애플", "호실적"), ("애플", "실적", "호조"), ("애플", "실적", "성장")],
    26: [("급등",), ("폭등",), ("반도체", "급등")],
    27: [("AI", "국방부"), ("AI", "계약", "국방"), ("AI", "계약", "정부")],
    28: [("폭락",), ("급락",), ("패닉",)],
    29: [("유가", "하락"), ("유가", "급락")],
    30: [("랠리",), ("연속", "상승")],
    31: [("매파",)],
    32: [("매파", "동결")],
    33: [("유가", "급등", "봉쇄"), ("유가", "급등", "이란")],
    34: [("내부", "분열"), ("의견", "갈등")],
    35: [("현금", "소각"), ("현금", "소진"), ("적자", "투자")],
    36: [("클라우드", "성장"), ("클라우드", "상승")],
    37: [("검색", "강세"), ("검색", "성장")],
    38: [("혼조",)],
    39: [("AI", "수익성", "우려"), ("AI", "목표", "미달")],
    40: [("실적", "대기"), ("실적", "앞두")],
    41: [("반도체", "매도"), ("반도체", "하락")],
    42: [("유가", "111달러")],
    43: [("UAE", "탈퇴"), ("OPEC", "탈퇴")],
    44: [("이란", "평화", "협상")],
    45: [("금리", "동결")],
    46: [("최고치",), ("신고가",)],
    47: [("호르무즈", "협상", "교착")],
    48: [("특사", "취소")],
    49: [("반도체", "18", "연속")],
    50: [("포", "테크놀로지", "폭락"), ("포", "테크놀로지", "급락")],
    51: [("퀄컴", "오픈AI")],
    52: [("중앙은행", "금리"), ("금리", "결정", "대기")],
    53: [("60일", "전쟁권한")],
    54: [("다크이글",), ("극초음속",)],
    55: [("6500톤",), ("6,500톤",)],
    56: [("아이언빔",)],
    57: [("여행금지", "UAE"), ("여행", "금지", "UAE")],
    58: [("봉쇄", "유가")],
    59: [("에너지", "물가", "환율")],
    60: [("휴전", "60일", "제외")],
}
NEUTRAL = (5, 12, 1)
RECENT_WINDOW = 3


def _present(term: str, text: str) -> bool:
    if re.fullmatch(r"[A-Za-z]+", term):
        return re.search(rf"(?<![A-Za-z]){term}(?![A-Za-z])", text) is not None
    if term[0].isdigit():
        return re.search(rf"(?<![\d.,]){re.escape(term)}", text) is not None
    if len(term) == 1:
        return re.search(rf"(?:^|\s){term}\s?", text) is not None
    return term in text


def rank(text: str) -> list[tuple[int, tuple[str, ...]]]:
    """(그림 번호, 일치한 규칙)을 구체적인 순서로 정렬한다."""
    scored = []
    for number, rules in EMOTICON_KEYWORDS.items():
        matched = [r for r in rules if all(_present(t, text) for t in r)]
        if matched:
            best = max(matched, key=lambda r: (len(r), sum(map(len, r))))
            # 구체성(단어 수) → 문장 끝에 가까운 서술어 우선 → 글자 수
            position = max(text.rfind(t) for t in best)
            scored.append(((len(best), position, sum(map(len, best))), number, best))
    scored.sort(key=lambda s: s[0], reverse=True)
    return [(number, rule) for _, number, rule in scored]


def load_assets(emoticon_dir: Path) -> dict[int, str]:
    assets = {}
    for path in sorted(emoticon_dir.glob("*.png")):
        if match := re.match(r"(\d+)_", path.name):
            assets[int(match[1])] = path.name
    if not any(n in assets for n in NEUTRAL):
        raise FileNotFoundError(f"기본 호랑이 PNG(01/05/12)가 없음: {emoticon_dir}")
    return assets


def plan_cues(
    segments: list[Segment], audio_ms: int, assets: dict[int, str], hints: list[str] | None = None
) -> list[dict]:
    """segment마다 cue 하나. hints는 스토리보드의 '화면 연출' 문구다."""
    cues, recent = [], []
    for i, (segment, (start, duration)) in enumerate(zip(segments, display_spans(segments, audio_ms))):
        candidates = rank(hints[i]) if hints and hints[i] else []
        candidates += rank(segment.text)
        candidates = [(n, rule) for n, rule in candidates if n in assets]
        neutral = [(n, ()) for n in NEUTRAL if n in assets]
        pool = candidates or neutral
        number, rule = next((c for c in pool if c[0] not in recent), pool[0])
        recent = [*recent, number][-RECENT_WINDOW:]
        cues.append(
            {
                "emoticonFileName": f"emoticon/{assets[number]}",
                "startMs": start,
                "durationMs": duration,
                "assetKind": "emoticon",
                "visualMode": "emoticon",
                "keywords": list(rule),
            }
        )
    return cues


def all_highlight_keywords() -> list[str]:
    terms = {t for rules in EMOTICON_KEYWORDS.values() for rule in rules for t in rule if len(t) > 1}
    return sorted(terms, key=lambda t: (-len(t), t))
