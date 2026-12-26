"""OpenAI Responses API Structured Outputs 호출."""

import json
from pathlib import Path

from ._retry import post_with_retry
from .jsonio import write_json

RESPONSES_URL = "https://api.openai.com/v1/responses"


def structured_response(
    *, api_key: str, model: str, system: str, user: str, name: str, schema: dict, raw_log: Path
) -> dict:
    response = post_with_retry(
        "OpenAI Responses",
        RESPONSES_URL,
        timeout=180.0,
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": model,
            "input": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "text": {
                "format": {"type": "json_schema", "name": name, "strict": True, "schema": schema}
            },
        },
    )
    data = response.json()
    write_json(raw_log, data)
    for item in data.get("output", []):
        for part in item.get("content") or []:
            if part.get("type") == "output_text":
                return json.loads(part["text"])
    raise ValueError(f"OpenAI 응답에 output_text가 없음 (status={data.get('status')})")
