"""Конфігурація Telegram-бота."""

from __future__ import annotations

import os
from dotenv import load_dotenv

load_dotenv()


def _get_int_env(name: str, default: int) -> int:
    """Зчитує цілочисельну змінну середовища або повертає значення за замовчуванням."""
    raw_value = os.getenv(name)
    if not raw_value:
        return default
    try:
        return int(raw_value)
    except ValueError as exc:
        raise ValueError(f"Змінна середовища {name} має бути цілим числом.") from exc


TOKEN: str | None = os.getenv("TOKEN")


def require_token() -> str:
    """Повертає токен бота або завершує запуск із зрозумілою помилкою."""
    if not TOKEN:
        raise ValueError("Не знайдено TOKEN у .env або змінних середовища!")
    return TOKEN

ADMIN_ID: int = _get_int_env("ADMIN_ID", 0)
COOLDOWN: int = _get_int_env("COOLDOWN", 3600)  # 1 година за замовчуванням
GOLDEN_CIGARETTE_CHANCE: float = 0.001  # 0.1% шанс випадіння за перекур
POCKET_CHRONOMETER_CHANCE: float = 0.01  # 1% шанс випадіння за перекур
POCKET_CHRONOMETER_CD_REDUCTION: int = 300  # Зменшення КД на 5 хвилин (300 сек)
POCKET_CHRONOMETER_TOP_RANK: int = 3  # Поріг рейтингу для нагороди Топ-3

DB_PATH: str = os.getenv("DB_PATH") or (
    "/workspace/data/smokes.db"
    if os.path.exists("/workspace/data")
    else "smokes.db"
)

SUPPORT_URL: str = os.getenv("SUPPORT_URL", "")
GUIDE_URL: str = os.getenv(
    "GUIDE_URL",
    "https://telegra.ph/Pos%D1%96bnik-Perekurchika-10-09",
)
BOT_URL: str = os.getenv("BOT_URL", "https://t.me/perekurbot69")

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL: str = (
    os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite").strip()
    or "gemini-2.5-flash-lite"
)
AI_COOLDOWN_SECONDS: int = _get_int_env("AI_COOLDOWN_SECONDS", 45)
AI_DAILY_LIMIT_PER_USER: int = _get_int_env("AI_DAILY_LIMIT_PER_USER", 15)
AI_MAX_OUTPUT_TOKENS: int = _get_int_env("AI_MAX_OUTPUT_TOKENS", 280)
AI_TIMEOUT_SECONDS: int = _get_int_env("AI_TIMEOUT_SECONDS", 20)
