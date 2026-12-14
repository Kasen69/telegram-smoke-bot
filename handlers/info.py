"""Обробник команди /info — особиста статистика користувача."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from config import BOT_URL
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /info."""

    @bot.message_handler(commands=["info"])
    def info_command(message: Message) -> None:
        track_chat(db, message)

        user_id = message.from_user.id
        user = db.get_user(user_id)

        if user is None:
            bot.reply_to(message, "У тебе ще немає статистики.")
            return

        rank = db.get_user_rank(user_id)
        bot.reply_to(
            message,
            f"📊 Статистика\n\n"
            f"👤 {user['username']}\n"
            f"🚬 Перекурів: {user['smokes']}\n"
            f"🏆 Місце в топі: #{rank}\n\n"
            f"🔗 {BOT_URL}",
        )
