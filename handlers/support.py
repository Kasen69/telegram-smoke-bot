"""Обробник команди /support — підтримка проєкту."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, Message

from config import SUPPORT_URL
from game_data.messages import SUPPORT_MESSAGE, SUPPORT_UNAVAILABLE_MESSAGE
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /support."""

    @bot.message_handler(commands=["support"])
    def support_command(message: Message) -> None:
        track_chat(db, message)

        if not SUPPORT_URL:
            bot.reply_to(message, SUPPORT_UNAVAILABLE_MESSAGE)
            return

        keyboard = InlineKeyboardMarkup()
        keyboard.add(
            InlineKeyboardButton(
                "❤️ Підтримати Перекурчика",
                url=SUPPORT_URL,
            )
        )
        bot.reply_to(
            message,
            SUPPORT_MESSAGE,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
