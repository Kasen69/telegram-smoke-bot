"""Обробник команди /top — таблиця лідерів."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from handlers.common import track_chat

TOP_MEDALS = ("🥇", "🥈", "🥉")


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /top."""

    @bot.message_handler(commands=["top"])
    def top_command(message: Message) -> None:
        track_chat(db, message)
        ranking = db.get_top()

        if not ranking:
            bot.reply_to(message, "🚭 Поки що ніхто не курив.")
            return

        lines = ["🏆 Топ курців\n"]
        for index, user in enumerate(ranking):
            place = TOP_MEDALS[index] if index < len(TOP_MEDALS) else f"{index + 1}."
            lines.append(f"{place} {user['username']} — {user['smokes']}")

        bot.send_message(message.chat.id, "\n".join(lines))
