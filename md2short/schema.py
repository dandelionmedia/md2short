from typing import Literal

from pydantic import BaseModel, Field

VisualMode = Literal["emoticon", "photo"]

DEFAULT_VOICES = {"ko": "v1jVu1Ky28piIPEJqRrm"}
CTA_TEXT = {"ko": "구독 + 알람"}
SCRIBE_LANG = {"ko": "kor"}
DEFAULT_MODEL = "gpt-5-mini"


class JobConfig(BaseModel):
    platform: Literal["youtube_shorts", "instagram_reels", "tiktok"] = "youtube_shorts"
    language: Literal["ko"] = "ko"
    voice_id: str = DEFAULT_VOICES["ko"]
    voice_speed: float = Field(1.0, ge=0.7, le=1.2)
    template_id: str = "tech_explainer"
    bg_color: str = "0xFFFFFF"
    chunk_size: int = Field(14, ge=1, le=24)
    engine: Literal["remotion"] = "remotion"
    visual_mode: VisualMode = "emoticon"
    model: str = DEFAULT_MODEL
    show_opening: bool = True
    show_outro: bool = False


class CaptionWord(BaseModel):
    text: str
    start: int
    end: int


class WordsDoc(BaseModel):
    language_code: str = "kor"
    audio_duration_ms: int
    text: str
    words: list[CaptionWord]


class Script(BaseModel):
    hook: str = ""
    body: str = ""
    cta: str = ""
    opening: str = ""
    plan: dict = Field(default_factory=dict)

    @property
    def content(self) -> str:
        return "\n".join(p for p in (self.hook, self.body, self.cta) if p)

    @property
    def full_text(self) -> str:
        return "\n".join(p for p in (self.opening, self.content) if p)
