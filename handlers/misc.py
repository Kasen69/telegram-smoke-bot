"""Обробник допоміжних текстових повідомлень (має реєструватися останнім)."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє фінальний обробник текстових повідомлень."""

    @bot.message_handler(func=lambda m: True)
    def handle_text_utilities(message: Message) -> None:
        if not message.text or not message.from_user:
            return

        if message.text.strip().lower() == "id":
            bot.reply_to(message, f"ID: {message.from_user.id}")
