"""숫자·약어의 한국어 발음 변환. TTS 입력과 Scribe 전사 정렬이 같은 규칙을 공유한다."""

import re

_DIGITS = "영일이삼사오육칠팔구"
_NATIVE_ONES = ["", "한", "두", "세", "네", "다섯", "여섯", "일곱", "여덟", "아홉"]
_NATIVE_TENS = ["", "열", "스물", "서른", "마흔", "쉰", "예순", "일흔", "여든", "아흔"]
_LETTERS = dict(
    zip(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
        "에이 비 씨 디 이 에프 지 에이치 아이 제이 케이 엘 엠 엔 오 피 큐 알 에스 티 유 브이 더블유 엑스 와이 지".split(),
    )
)
# 철자가 아니라 단어로 읽는 약어
_WORD_ACRONYMS = {"OPEC": "오펙", "NATO": "나토", "NASA": "나사", "FOMO": "포모", "UAE": "유에이이"}
# Scribe가 약어를 줄여 전사하는 형태
_ACRONYM_KO_VARIANTS = {
    "에센피": "에스앤피",
    "에스엔피": "에스앤피",
    "에스 앤 피": "에스앤피",
    "에스 엔 피": "에스앤피",
    "에셈피": "에스앤피",
}

NUMBER = r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?"
_UNITS = [
    (r"%\s?(?:p|포인트)", "퍼센트포인트"),
    (r"%", "퍼센트"),
    (r"bp(?![A-Za-z])", "베이시스포인트"),
    (r"p(?![A-Za-z])", "포인트"),
]
_NATIVE_COUNTER = r"\s?(?:번째|개(?![월년국])|명|시간|시(?=\s|에|까지|부터|$)|살|가지|곳|마리|배(?![럴당])|달(?!러))"


def sino(n: int) -> str:
    if n == 0:
        return "영"
    out = ""
    for power, unit in ((16, "경"), (12, "조"), (8, "억"), (4, "만"), (0, "")):
        group = n // 10**power % 10000
        if not group:
            continue
        text = ""
        for p, u in ((3, "천"), (2, "백"), (1, "십"), (0, "")):
            d = group // 10**p % 10
            if d:
                text += ("" if d == 1 and u else _DIGITS[d]) + u
        out += ("" if unit == "만" and text == "일" else text) + unit
    return out


def native(n: int) -> str:
    if n == 20:
        return "스무"
    return _NATIVE_TENS[n // 10] + _NATIVE_ONES[n % 10]


def read_number(token: str) -> str:
    whole, _, frac = token.replace(",", "").partition(".")
    text = sino(int(whole))
    return text + "점" + "".join(_DIGITS[int(d)] for d in frac) if frac else text


def _read_counted(match: re.Match) -> str:
    n = int(match[1])
    return (native(n) if 1 <= n < 100 else sino(n)) + match[2]


def _read_acronym(match: re.Match) -> str:
    word = match[0]
    return _WORD_ACRONYMS.get(word) or "".join(_LETTERS[c] for c in word)


def to_spoken(text: str) -> str:
    """표시용 텍스트의 숫자·기호·약어를 읽는 그대로의 한글로 바꾼다."""
    text = re.sub(r"S&P\s?(?=\d)", "에스앤피 ", text)
    text = text.replace("S&P", "에스앤피")
    text = re.sub(rf"\$\s?({NUMBER})\s?((?:천|백|십)?[만억조])?", r"\1\2달러", text)
    text = re.sub(rf"({NUMBER})(%?)\s?[~∼～]\s?(?=\d)", r"\1\2에서 ", text)
    text = re.sub(r"(?:(?<=\s)|^)[-−–](?=\d)", "마이너스 ", text)
    text = re.sub(r"(?:(?<=\s)|^)\+(?=\d)", "플러스 ", text)
    for unit, spoken in _UNITS:
        text = re.sub(rf"(?<=\d)\s?{unit}", f" {spoken}", text)
    text = re.sub(r"(?<![\d.,])0?6월", "유월", text)
    text = re.sub(r"(?<![\d.,])10월", "시월", text)
    text = re.sub(rf"(?<![\d.,])(\d{{1,2}})({_NATIVE_COUNTER})", _read_counted, text)
    text = re.sub(NUMBER, lambda m: read_number(m[0]), text)
    return re.sub(r"(?<![A-Za-z])[A-Z]{2,5}(?![A-Za-z])", _read_acronym, text)


def canonical(text: str) -> str:
    """표기 차이를 제거한 비교용 문자열 (한글·영문 소문자만)."""
    for variant, base in _ACRONYM_KO_VARIANTS.items():
        text = text.replace(variant, base)
    return re.sub(r"[^가-힣a-z]", "", to_spoken(text).lower())
