"""시간 단위 변환의 유일한 헬퍼. 다른 모듈에서 ms/frame 변환을 직접 쓰지 않는다."""

FPS = 30


def seconds_to_ms(seconds: float) -> int:
    return round(float(seconds) * 1000)


def ms_to_frames(ms: int) -> int:
    return round(ms * FPS / 1000)
