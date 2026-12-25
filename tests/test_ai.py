"""Юніт-тести для Gemini AI сервісу (`services/ai_service.py`) та хендлера (`handlers/ai.py`)."""

from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from game_data.messages import (
    AI_DISABLED_MESSAGE,
    AI_ERROR_MESSAGE,
    AI_PROMPT_TOO_LONG_MESSAGE,
    AI_RATE_LIMIT_MESSAGE,
    AI_USAGE_MESSAGE,
)
import handlers.ai as ai_handler
from services.ai_service import (
    AIService,
    MAX_PROMPT_LENGTH,
    SYSTEM_PROMPT,
    sanitize_response,
)


class FakeClock:
    """Керований годинник для детермінованого тестування кулдаунів і добового ліміту."""

    def __init__(self, initial: float = 1_700_000_000.0) -> None:
        self.current = initial

    def __call__(self) -> float:
        return self.current

    def advance(self, seconds: float) -> None:
        self.current += seconds


class FakeBot:
    """Мінімальний мок `telebot.TeleBot` для тестування реєстрації та виклику хендлерів."""

    def __init__(self, bot_id: int = 777) -> None:
        self.bot_id = bot_id
        self.command_handlers: dict[str, object] = {}
        self.func_handlers: list[tuple[object, object]] = []
        self.replies: list[str] = []
        self.chat_actions: list[tuple[int, str]] = []

    def get_me(self) -> SimpleNamespace:
        return SimpleNamespace(id=self.bot_id, is_bot=True)

    def message_handler(self, commands=None, func=None, **kwargs):
        def decorator(handler):
            if commands:
                for cmd in commands:
                    self.command_handlers[cmd] = handler
            if func is not None:
                self.func_handlers.append((func, handler))
            return handler

        return decorator

    def reply_to(self, message, text: str, **kwargs) -> None:
        self.replies.append(text)

    def send_chat_action(self, chat_id: int, action: str) -> None:
        self.chat_actions.append((chat_id, action))


class FakeDB:
    """Мінімальний мок БД для відстеження викликів `add_chat`."""

    def __init__(self) -> None:
        self.tracked_chats: list[tuple[int, str]] = []

    def add_chat(self, chat_id: int, chat_type: str) -> None:
        self.tracked_chats.append((chat_id, chat_type))


def make_message(
    user_id: int = 101,
    text: str = "/ask Привіт",
    chat_id: int = -100500,
    chat_type: str = "supergroup",
    reply_from_id: int | None = None,
    is_bot: bool = False,
) -> SimpleNamespace:
    reply_to_message = None
    if reply_from_id is not None:
        reply_to_message = SimpleNamespace(
            from_user=SimpleNamespace(id=reply_from_id, is_bot=(reply_from_id == 777))
        )
    return SimpleNamespace(
        from_user=SimpleNamespace(id=user_id, first_name="Олег", is_bot=is_bot),
        chat=SimpleNamespace(id=chat_id, type=chat_type),
        text=text,
        reply_to_message=reply_to_message,
    )


def make_mock_client(text: str = "Тримай коротку відповідь від Перекурчика!") -> MagicMock:
    client = MagicMock()
    client.models.generate_content.return_value = SimpleNamespace(text=text)
    return client


def _get_config_value(config_obj: object, key: str):
    if isinstance(config_obj, dict):
        return config_obj.get(key)
    return getattr(config_obj, key, None)


def test_missing_api_key_returns_disabled() -> None:
    service = AIService(api_key="")
    assert service.is_enabled is False

    result = service.ask(user_id=1, prompt="Як справи?")
    assert result.status == "disabled"
    assert result.text == AI_DISABLED_MESSAGE

    # Перевірка через хендлер /ask
    bot = FakeBot()
    db = FakeDB()
    ai_handler.register(bot, db, service)

    ask_cmd = bot.command_handlers["ask"]
    ask_cmd(make_message(text="/ask Як справи?", chat_id=55, chat_type="private"))

    assert bot.replies == [AI_DISABLED_MESSAGE]
    assert bot.chat_actions == []
    assert db.tracked_chats == [(55, "private")]


def test_empty_prompt_returns_usage_hint() -> None:
    client = make_mock_client()
    service = AIService(api_key="test-key", client=client)

    for empty_input in ("", "   ", "\n\t "):
        result = service.ask(user_id=1, prompt=empty_input)
        assert result.status == "empty_prompt"
        assert result.text == AI_USAGE_MESSAGE

    client.models.generate_content.assert_not_called()

    # Перевірка команд /ask та /ask@botname без тексту
    bot = FakeBot()
    db = FakeDB()
    ai_handler.register(bot, db, service)
    ask_cmd = bot.command_handlers["ask"]

    ask_cmd(make_message(text="/ask"))
    ask_cmd(make_message(text="/ask@Pitpivo69bot   "))

    assert bot.replies == [AI_USAGE_MESSAGE, AI_USAGE_MESSAGE]
    client.models.generate_content.assert_not_called()


def test_prompt_too_long_rejected() -> None:
    client = make_mock_client()
    service = AIService(api_key="test-key", client=client)

    result = service.ask(user_id=1, prompt="а" * (MAX_PROMPT_LENGTH + 1))
    assert result.status == "prompt_too_long"
    assert result.text == AI_PROMPT_TOO_LONG_MESSAGE
    client.models.generate_content.assert_not_called()


def test_successful_response_and_sanitization() -> None:
    raw_reply = (
        "### Порада\n"
        "**Кава** на перекурі завжди `смачніша`!\n\n\n"
        "Головне — не забудь повернутися до справ."
    )
    client = make_mock_client(text=raw_reply)
    service = AIService(
        api_key="test-key",
        model="gemini-3.5-flash-lite",
        max_output_tokens=280,
        daily_limit=15,
        client=client,
    )

    bot = FakeBot()
    db = FakeDB()
    ai_handler.register(bot, db, service)
    ask_cmd = bot.command_handlers["ask"]

    ask_cmd(
        make_message(
            user_id=42,
            text="/ask@Pitpivo69bot Чому кава смачніша?",
            chat_id=-100999,
            chat_type="supergroup",
        )
    )

    assert len(bot.replies) == 1
    assert bot.replies[0] == (
        "Порада\n"
        "Кава на перекурі завжди смачніша!\n\n"
        "Головне — не забудь повернутися до справ."
    )
    assert bot.chat_actions == [(-100999, "typing")]

    client.models.generate_content.assert_called_once()
    call_kwargs = client.models.generate_content.call_args.kwargs
    assert call_kwargs["model"] == "gemini-3.5-flash-lite"
    assert call_kwargs["contents"] == "Чому кава смачніша?"
    assert _get_config_value(call_kwargs["config"], "system_instruction") == SYSTEM_PROMPT
    assert _get_config_value(call_kwargs["config"], "max_output_tokens") == 280


def test_sanitize_response_truncates_long_text() -> None:
    long_text = "слово " * 300
    sanitized = sanitize_response(long_text, max_length=100)
    assert len(sanitized) <= 100
    assert sanitized.endswith("…")


def test_cooldown_blocks_repeat_and_allows_after_expiry() -> None:
    clock = FakeClock()
    client = make_mock_client(text="Коротка відповідь.")
    service = AIService(
        api_key="test-key",
        cooldown_seconds=45,
        daily_limit=15,
        client=client,
        time_func=clock,
    )

    first = service.ask(user_id=1, prompt="Питання 1")
    assert first.status == "ok"
    assert first.daily_remaining == 14

    # Через 10 секунд той самий користувач ще на кулдауні (залишилось 35 сек)
    clock.advance(10)
    blocked = service.ask(user_id=1, prompt="Питання 2")
    assert blocked.status == "cooldown"
    assert blocked.retry_after == 35
    assert "35 сек" in blocked.text
    assert "14" in blocked.text

    # Інший користувач має незалежний кулдаун
    other_user = service.ask(user_id=2, prompt="Питання від іншого")
    assert other_user.status == "ok"

    # Після завершення 45 секунд користувач 1 знову може питати
    clock.advance(35)
    after_cd = service.ask(user_id=1, prompt="Питання 3")
    assert after_cd.status == "ok"
    assert after_cd.daily_remaining == 13
    assert client.models.generate_content.call_count == 3


def test_daily_limit_blocks_excess_and_resets_next_day() -> None:
    clock = FakeClock()
    client = make_mock_client(text="Відповідь.")
    service = AIService(
        api_key="test-key",
        cooldown_seconds=0,
        daily_limit=2,
        client=client,
        time_func=clock,
    )

    r1 = service.ask(user_id=7, prompt="Запит 1")
    r2 = service.ask(user_id=7, prompt="Запит 2")
    r3 = service.ask(user_id=7, prompt="Запит 3")

    assert r1.status == "ok"
    assert r1.daily_remaining == 1
    assert r2.status == "ok"
    assert r2.daily_remaining == 0
    assert r3.status == "daily_limit"
    assert "2/2" in r3.text
    assert client.models.generate_content.call_count == 2

    # Наступної доби (UTC) ліміт скидається
    clock.advance(86_400)
    next_day = service.ask(user_id=7, prompt="Запит завтра")
    assert next_day.status == "ok"
    assert next_day.daily_remaining == 1
    assert client.models.generate_content.call_count == 3


class FakeRateLimitError(Exception):
    """Імітація помилки 429 від Gemini API."""

    def __init__(self, message: str = "429 RESOURCE_EXHAUSTED") -> None:
        super().__init__(message)
        self.code = 429


@pytest.mark.parametrize(
    ("side_effect", "expected_text"),
    [
        (TimeoutError("Read timed out"), AI_ERROR_MESSAGE),
        (FakeRateLimitError(), AI_RATE_LIMIT_MESSAGE),
        (ConnectionError("Network unreachable"), AI_ERROR_MESSAGE),
        (SimpleNamespace(text="   "), AI_ERROR_MESSAGE),
    ],
)
def test_api_errors_handled_gracefully_and_preserve_daily_quota(
    side_effect: object,
    expected_text: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    clock = FakeClock()
    client = MagicMock()
    if isinstance(side_effect, Exception):
        client.models.generate_content.side_effect = side_effect
    else:
        client.models.generate_content.return_value = side_effect

    service = AIService(
        api_key="test-key",
        cooldown_seconds=10,
        daily_limit=1,
        client=client,
        time_func=clock,
    )

    with caplog.at_level(logging.WARNING):
        result = service.ask(user_id=5, prompt="Чи є тут хтось?")

    assert result.status == "error"
    assert result.text == expected_text
    assert result.daily_remaining == 1
    assert caplog.records  # Помилка обов'язково залогована

    # Денний ліміт (1) не згорів через помилку API — після КД запит проходить
    clock.advance(15)
    client.models.generate_content.side_effect = None
    client.models.generate_content.return_value = SimpleNamespace(text="Я повернувся!")
    recovered = service.ask(user_id=5, prompt="Знову привіт")
    assert recovered.status == "ok"
    assert recovered.text == "Я повернувся!"


def test_reply_to_bot_triggers_ai_and_ignores_commands_and_id() -> None:
    client = make_mock_client(text="Авжеж, тримай відповідь на реплай!")
    service = AIService(api_key="test-key", cooldown_seconds=0, client=client)

    bot = FakeBot(bot_id=777)
    db = FakeDB()
    ai_handler.register(bot, db, service)

    assert len(bot.func_handlers) == 1
    predicate, reply_handler = bot.func_handlers[0]

    # Команди, 'id' та реплаї іншим людям не мають перехоплюватись
    assert predicate(make_message(text="/smoke", reply_from_id=777)) is False
    assert predicate(make_message(text="id", reply_from_id=777)) is False
    assert predicate(make_message(text="Привіт", reply_from_id=999)) is False
    assert predicate(make_message(text="Привіт", reply_from_id=None)) is False

    # Звичайний реплай на повідомлення бота — спрацьовує
    valid_reply = make_message(text="Розкажи щось смішне", reply_from_id=777)
    assert predicate(valid_reply) is True

    reply_handler(valid_reply)
    assert bot.replies == ["Авжеж, тримай відповідь на реплай!"]

    # Якщо ШІ вимкнений (немає ключа), реплай не перехоплюється
    disabled_bot = FakeBot(bot_id=777)
    ai_handler.register(disabled_bot, db, AIService(api_key=""))
    disabled_predicate, _ = disabled_bot.func_handlers[0]
    assert disabled_predicate(valid_reply) is False
