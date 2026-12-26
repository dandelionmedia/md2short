"""외부 API POST 공용 재시도: 429/5xx/timeout/transport error 최대 3회 재시도."""

import time

import httpx

BACKOFF_SECONDS = (0.5, 1.0, 2.0)


class ApiError(RuntimeError):
    def __init__(self, service: str, status: int | None, body: str):
        self.status = status
        self.body = body
        super().__init__(f"{service} 호출 실패 (HTTP {status}): {body[:500]}")


def post_with_retry(service: str, url: str, *, timeout: float = 120.0, **kwargs) -> httpx.Response:
    """kwargs는 httpx.post로 전달된다. 파일은 재전송이 가능하도록 bytes로 넘긴다."""
    for attempt in range(len(BACKOFF_SECONDS) + 1):
        try:
            response = httpx.post(url, timeout=timeout, **kwargs)
        except httpx.TransportError as exc:
            error = ApiError(service, None, f"{type(exc).__name__}: {exc}")
        else:
            if response.is_success:
                return response
            error = ApiError(service, response.status_code, response.text)
            if response.status_code != 429 and response.status_code < 500:
                raise error
        if attempt < len(BACKOFF_SECONDS):
            time.sleep(BACKOFF_SECONDS[attempt])
    raise error
