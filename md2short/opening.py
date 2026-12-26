from datetime import date

from .schema import WordsDoc


def spoken_opening(today: date) -> str:
    return f"{today.month}월 {today.day}일 데이브리핑입니다."


def visual_opening(today: date) -> str:
    return f"{today:%y}년 {today.month}월 {today.day}일\n데이브리핑"


def find_opening_words(doc: WordsDoc) -> int:
    """오프닝 문구가 차지하는 단어 수. 찾지 못하면 0."""
    for i, word in enumerate(doc.words[:8]):
        if "브리핑" in word.text:
            return i + 1
    return 0
