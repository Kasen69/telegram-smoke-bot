"""Сервіс коротких ШІ-відповідей через Google Gemini API (`google-genai`)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
import logging
import math
import re
import threading
import time
from typing import Any, Callable

from config import (
    AI_COOLDOWN_SECONDS,
    AI_DAILY_LIMIT_PER_USER,
    AI_MAX_OUTPUT_TOKENS,
    AI_TIMEOUT_SECONDS,
    GEMINI_API_KEY,
    GEMINI_MODEL,
)
from game_data.messages import (
    AI_COOLDOWN_MESSAGE_TEMPLATE,
    AI_DAILY_LIMIT_MESSAGE_TEMPLATE,
    AI_DISABLED_MESSAGE,
    AI_ERROR_MESSAGE,
    AI_PROMPT_TOO_LONG_MESSAGE,
    AI_RATE_LIMIT_MESSAGE,
    AI_USAGE_MESSAGE,
)

logger = logging.getLogger(__name__)

MAX_PROMPT_LENGTH = 1000
MAX_RESPONSE_LENGTH = 1200

SYSTEM_PROMPT = (
    "Ти — «Перекурчик», дружній і дотепний Telegram-бот для чату друзів. "
    "Відповідай завжди українською мовою, коротко й по суті — 2–4 речення. "
    "Додавай легкий невимушений гумор, але без токсичності, образ, моралізаторства "
    "та довгих простирадл тексту. Не використовуй складну Markdown-розмітку чи таблиці — "
    "пиши простим живим текстом для Telegram."
)

_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CODE_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\n?|```")
_HEADING_RE = re.compile(r"(?m)^\s{0,3}#{1,6}\s+")
_BOLD_RE = re.compile(r"\*\*(.+?)\*\*|__(.+?)__")
_INLINE_CODE_RE = re.compile(r"`([^`]+)`")
_EXCESS_NEWLINES_RE = re.compile(r"\n{3,}")


@dataclass(frozen=True)
class AIResult:
    """Результат обробки ШІ-запиту користувача."""

    status: str
    text: str
    retry_after: int = 0
    daily_remaining: int = 0


@dataclass
class _UserUsage:
    """Стан лімітів запитів для одного користувача."""

    last_request_ts: float | None = None
    day: date | None = None
    daily_count: int = 0


def format_cooldown(seconds: int) -> str:
    """Форматує залишок часу кулдауну у читабельний вигляд."""
    safe_seconds = max(1, int(seconds))
    if safe_seconds < 60:
        return f"{safe_seconds} сек"

    minutes, rem_seconds = divmod(safe_seconds, 60)
    if rem_seconds > 0:
        return f"{minutes} хв {rem_seconds} сек"
    return f"{minutes} хв"


def sanitize_response(
    raw_text: str,
    max_length: int = MAX_RESPONSE_LENGTH,
) -> str:
    """Очищує та безпечно форматує відповідь моделі для відправки в Telegram."""
    if not raw_text:
        return ""

    text = _CONTROL_CHARS_RE.sub("", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CODE_FENCE_RE.sub("", text)
    text = _HEADING_RE.sub("", text)
    text = _BOLD_RE.sub(lambda m: m.group(1) or m.group(2) or "", text)
    text = _INLINE_CODE_RE.sub(r"\1", text)
    text = _EXCESS_NEWLINES_RE.sub("\n\n", text)
    text = text.strip()

    if len(text) > max_length:
        truncated = text[: max_length - 1].rsplit(" ", 1)[0].rstrip()
        if not truncated:
            truncated = text[: max_length - 1]
        text = f"{truncated}…"

    return text


class AIService:
    """Інкапсулює звернення до Google Gemini API та захист лімітів на користувача."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-3.5-flash-lite",
        cooldown_seconds: int = 45,
        daily_limit: int = 15,
        max_output_tokens: int = 280,
        timeout_seconds: int = 20,
        client: Any | None = None,
        time_func: Callable[[], float] = time.time,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model = (model or "gemini-3.5-flash-lite").strip()
        self.cooldown_seconds = max(0, int(cooldown_seconds))
        self.daily_limit = max(0, int(daily_limit))
        self.max_output_tokens = max(1, int(max_output_tokens))
        self.timeout_seconds = max(1, int(timeout_seconds))
        self._client = client
        self._time_func = time_func
        self._lock = threading.Lock()
        self._usage: dict[int, _UserUsage] = {}

    @property
    def is_enabled(self) -> bool:
        """Повертає True, якщо ШІ-функція налаштована й активна."""
        return bool(self.api_key or self._client is not None)

    def _get_client(self) -> Any:
        """Ліниво ініціалізує клієнт `google-genai` із налаштованим таймаутом."""
        if self._client is not None:
            return self._client

        with self._lock:
            if self._client is not None:
                return self._client

            from google import genai
            from google.genai import types

            self._client = genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(
                    timeout=self.timeout_seconds * 1000,
                ),
            )
            return self._client

    def _build_generate_config(self) -> Any:
        """Формує конфігурацію генерації (системний промпт та ліміт токенів)."""
        config_kwargs = {
            "system_instruction": SYSTEM_PROMPT,
            "max_output_tokens": self.max_output_tokens,
            "temperature": 0.7,
        }
        try:
            from google.genai import types
        except ImportError:
            return config_kwargs
        return types.GenerateContentConfig(**config_kwargs)

    @staticmethod
    def _is_rate_limit_error(exc: Exception) -> bool:
        """Перевіряє, чи є помилка відповіддю 429 (rate limit / quota exhausted)."""
        code = getattr(exc, "code", None) or getattr(exc, "status_code", None)
        if code == 429:
            return True
        message = str(exc).upper()
        return "429" in message or "RESOURCE_EXHAUSTED" in message

    def _rollback_daily_count(self, user_id: int, request_day: date) -> None:
        """Повертає списану денну спробу, якщо запит до API завершився помилкою."""
        with self._lock:
            usage = self._usage.get(user_id)
            if usage is not None and usage.day == request_day and usage.daily_count > 0:
                usage.daily_count -= 1

    def ask(self, user_id: int, prompt: str) -> AIResult:
        """Перевіряє ліміти, виконує запит до Gemini API та повертає безпечну відповідь."""
        if not self.is_enabled:
            return AIResult(status="disabled", text=AI_DISABLED_MESSAGE)

        cleaned_prompt = (prompt or "").strip()
        if not cleaned_prompt:
            return AIResult(status="empty_prompt", text=AI_USAGE_MESSAGE)

        if len(cleaned_prompt) > MAX_PROMPT_LENGTH:
            return AIResult(status="prompt_too_long", text=AI_PROMPT_TOO_LONG_MESSAGE)

        with self._lock:
            now = self._time_func()
            today = datetime.fromtimestamp(now, tz=timezone.utc).date()
            usage = self._usage.setdefault(user_id, _UserUsage())

            if usage.day != today:
                usage.day = today
                usage.daily_count = 0

            if self.daily_limit <= 0 or usage.daily_count >= self.daily_limit:
                return AIResult(
                    status="daily_limit",
                    text=AI_DAILY_LIMIT_MESSAGE_TEMPLATE.format(
                        limit=self.daily_limit,
                    ),
                    daily_remaining=0,
                )

            if self.cooldown_seconds > 0 and usage.last_request_ts is not None:
                elapsed = now - usage.last_request_ts
                if elapsed < self.cooldown_seconds:
                    retry_after = max(1, math.ceil(self.cooldown_seconds - elapsed))
                    remaining = max(0, self.daily_limit - usage.daily_count)
                    return AIResult(
                        status="cooldown",
                        text=AI_COOLDOWN_MESSAGE_TEMPLATE.format(
                            wait_time=format_cooldown(retry_after),
                            remaining=remaining,
                        ),
                        retry_after=retry_after,
                        daily_remaining=remaining,
                    )

            usage.last_request_ts = now
            usage.daily_count += 1
            daily_remaining = max(0, self.daily_limit - usage.daily_count)

        try:
            client = self._get_client()
            response = client.models.generate_content(
                model=self.model,
                contents=cleaned_prompt,
                config=self._build_generate_config(),
            )
            raw_text = getattr(response, "text", None) or ""
            answer = sanitize_response(raw_text)
            if not answer:
                raise ValueError("Gemini API повернув порожню відповідь.")
        except Exception as exc:
            self._rollback_daily_count(user_id, today)
            restored_remaining = min(self.daily_limit, daily_remaining + 1)

            if self._is_rate_limit_error(exc):
                logger.warning(
                    "Gemini API rate limit (429) для user_id=%s: %s",
                    user_id,
                    exc,
                )
                return AIResult(
                    status="error",
                    text=AI_RATE_LIMIT_MESSAGE,
                    daily_remaining=restored_remaining,
                )

            logger.exception(
                "Помилка звернення до Gemini API для user_id=%s: %s",
                user_id,
                exc,
            )
            return AIResult(
                status="error",
                text=AI_ERROR_MESSAGE,
                daily_remaining=restored_remaining,
            )

        return AIResult(
            status="ok",
            text=answer,
            daily_remaining=daily_remaining,
        )


def create_ai_service() -> AIService:
    """Створює екземпляр `AIService` на основі змінних конфігурації."""
    return AIService(
        api_key=GEMINI_API_KEY,
        model=GEMINI_MODEL,
        cooldown_seconds=AI_COOLDOWN_SECONDS,
        daily_limit=AI_DAILY_LIMIT_PER_USER,
        max_output_tokens=AI_MAX_OUTPUT_TOKENS,
        timeout_seconds=AI_TIMEOUT_SECONDS,
    )
