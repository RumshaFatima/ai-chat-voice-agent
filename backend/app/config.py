"""Settings from environment variables. Keep real values in .env, never in git."""

import os
from dataclasses import dataclass, field


def _env(name: str, default: str = ""):
    return field(default_factory=lambda: os.getenv(name, default))


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str = _env("GEMINI_API_KEY")
    text_model: str = _env("TEXT_MODEL")
    voice_model: str = _env("VOICE_MODEL")
    voice_name: str = _env("VOICE_NAME", "Kore")
    ghl_token: str = _env("GHL_TOKEN")
    ghl_location_id: str = _env("GHL_LOCATION_ID")
    ghl_calendar_id: str = _env("GHL_CALENDAR_ID")
    turnstile_secret: str = _env("TURNSTILE_SECRET_KEY")
    allowed_origins: str = _env("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    business_name: str = _env("BUSINESS_NAME", "our company")
    bot_enabled: str = _env("BOT_ENABLED", "true")
    max_messages: int = 50
    call_minutes: int = 10
