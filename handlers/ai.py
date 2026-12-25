"""Обробник команди /ask та відповідей на реплаї до повідомлень бота (Gemini AI)."""

from __future__ import annotations

import logging
from typing import Any

from telebot import TeleBot
from telebot.types import Message

from handlers.common import track_chat
from services.ai_service import AIService

logger = logging.getLogger(__name__)


def extract_ask_prompt(text: str | None) -> str:
    """Витягує текст питання після команди /ask або /ask@botname."""
    if not text:
        return ""
    parts = text.strip().split(maxsplit=1)
    if len(parts) < 2:
        return ""
    return parts[1].strip()


def _send_typing_safely(bot: TeleBot, chat_id: int) -> None:
    """Намагається показати індикатор набору тексту без переривання основної логіки."""
    send_action = getattr(bot, "send_chat_action", None)
    if send_action is None:
        return
    try:
        send_action(chat_id, "typing")
    except Exception:
        logger.debug("Не вдалося відправити chat_action='typing' у чат %s.", chat_id)


def _reply_with_ai(
    bot: TeleBot,
    ai_service: AIService,
    message: Message,
    prompt: str,
    reply_to_bot_message: Any | None = None,
) -> None:
    """Отримує відповідь від `AIService`, надсилає її та зберігає гілку діалогу."""
    if not message.from_user:
        return

    if ai_service.is_enabled and prompt:
        _send_typing_safely(bot, message.chat.id)

    reply_to_message_id = (
        getattr(reply_to_bot_message, "message_id", None)
        if reply_to_bot_message is not None
        else None
    )
    reply_to_text = (
        (
            getattr(reply_to_bot_message, "text", None)
            or getattr(reply_to_bot_message, "caption", None)
        )
        if reply_to_bot_message is not None
        else None
    )

    result = ai_service.ask(
        message.from_user.id,
        prompt,
        chat_id=message.chat.id,
        reply_to_message_id=reply_to_message_id,
        reply_to_text=reply_to_text,
    )
    sent = bot.reply_to(message, result.text)
    sent_message_id = getattr(sent, "message_id", None)
    if result.status == "ok" and sent_message_id is not None and result.history:
        ai_service.save_thread(message.chat.id, int(sent_message_id), result.history)


def register(bot: TeleBot, db: Any, ai_service: AIService) -> None:
    """Реєструє команду /ask та обробник реплаїв до повідомлень бота."""
    cached_bot_id: dict[str, int | None] = {"value": None}

    def _get_bot_id() -> int | None:
        if cached_bot_id["value"] is not None:
            return cached_bot_id["value"]

        token = getattr(bot, "token", None)
        if isinstance(token, str) and ":" in token:
            prefix = token.split(":", 1)[0]
            if prefix.isdigit():
                cached_bot_id["value"] = int(prefix)
                return cached_bot_id["value"]

        try:
            bot_user = getattr(bot, "user", None)
            if bot_user is not None and getattr(bot_user, "id", None) is not None:
                cached_bot_id["value"] = int(bot_user.id)
                return cached_bot_id["value"]
        except Exception:
            logger.debug("Не вдалося прочитати bot.user для перевірки реплаю.")

        get_me = getattr(bot, "get_me", None)
        if callable(get_me):
            try:
                me = get_me()
                if me is not None and getattr(me, "id", None) is not None:
                    cached_bot_id["value"] = int(me.id)
                    return cached_bot_id["value"]
            except Exception:
                logger.debug("Не вдалося отримати bot.get_me() для перевірки реплаю.")

        return None

    def _is_message_from_bot(target_message: Any | None) -> bool:
        target_user = getattr(target_message, "from_user", None)
        if target_user is None:
            return False
        bot_id = _get_bot_id()
        return bot_id is not None and target_user.id == bot_id

    def _is_reply_to_bot(message: Message) -> bool:
        if not ai_service.is_enabled:
            return False
        if not message.text or not message.from_user:
            return False
        if getattr(message.from_user, "is_bot", False):
            return False

        text = message.text.strip()
        if not text or text.startswith("/") or text.lower() == "id":
            return False

        reply = getattr(message, "reply_to_message", None)
        return _is_message_from_bot(reply)

    @bot.message_handler(commands=["ask"])
    def ask_command(message: Message) -> None:
        track_chat(db, message)
        prompt = extract_ask_prompt(message.text)
        reply = getattr(message, "reply_to_message", None)
        reply_to_bot = reply if _is_message_from_bot(reply) else None
        _reply_with_ai(bot, ai_service, message, prompt, reply_to_bot_message=reply_to_bot)

    @bot.message_handler(func=_is_reply_to_bot)
    def reply_to_bot_ai(message: Message) -> None:
        track_chat(db, message)
        prompt = (message.text or "").strip()
        reply = getattr(message, "reply_to_message", None)
        _reply_with_ai(bot, ai_service, message, prompt, reply_to_bot_message=reply)
