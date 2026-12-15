"""Обробник команди /start."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from game_data.messages import START_MESSAGE
from handlers.common import ensure_user, track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /start."""

    @bot.message_handler(commands=["start"])
    def start_command(message: Message) -> None:
        track_chat(db, message)
        ensure_user(db, message)
        bot.send_message(message.chat.id, START_MESSAGE)
