"""Обробник команди /help — посилання на посібник користувача."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import GUIDE_URL
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /help."""

    @bot.message_handler(commands=["help"])
    def help_command(message: Message) -> None:
        track_chat(db, message)

        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton(
                "📖 Посібник Перекурчика",
                url=GUIDE_URL,
            )
        )
        bot.reply_to(message, "👇", reply_markup=keyboard)
