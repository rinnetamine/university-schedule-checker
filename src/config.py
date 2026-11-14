"""Configuration loader for the student schedule bot."""

from __future__ import annotations

import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    portal_base_url: str
    portal_username: str
    portal_password: str
    telegram_bot_token: str
    telegram_chat_id: str
    state_file: str = "state.json"
    notify_on_first_run: bool = False
    timezone: str = "Europe/Riga"


def _require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Missing required environment variable: {name}")
    return value


def load_config() -> Config:
    """Load configuration from .env (if present) and environment variables."""
    load_dotenv()
    portal_url = os.getenv("PORTAL_BASE_URL", "https://my.tsi.lv").strip() or "https://my.tsi.lv"
    return Config(
        portal_base_url=portal_url.rstrip("/"),
        portal_username=_require_env("PORTAL_USERNAME"),
        portal_password=_require_env("PORTAL_PASSWORD"),
        telegram_bot_token=_require_env("TELEGRAM_BOT_TOKEN"),
        telegram_chat_id=_require_env("TELEGRAM_CHAT_ID"),
        state_file=os.getenv("STATE_FILE", "state.json").strip() or "state.json",
        notify_on_first_run=os.getenv("NOTIFY_ON_FIRST_RUN", "false").strip().lower()
        in {"1", "true", "yes"},
        timezone=os.getenv("TIMEZONE", "Europe/Riga").strip() or "Europe/Riga",
    )
