"""Обробник команди /promo — активація промокодів."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from game_data.messages import REGISTER_REQUIRED_MESSAGE
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /promo."""

    @bot.message_handler(commands=["promo"])
    def promo_command(message: Message) -> None:
        track_chat(db, message)

        args = (message.text or "").split(maxsplit=1)
        if len(args) < 2:
            bot.reply_to(message, "❌ Використання:\n/promo КОД")
            return

        user_id = message.from_user.id
        code = args[1].strip().upper()
        promo = db.get_promo(code)

        if promo is None:
            bot.reply_to(message, "❌ Такого бонус-коду не існує.")
            return

        if db.is_promo_used(user_id, code):
            bot.reply_to(message, "❌ Ти вже використав цей бонус-код.")
            return

        if promo["type"] == "reset_cd":
            user = db.get_user(user_id)
            if user is None:
                bot.reply_to(message, REGISTER_REQUIRED_MESSAGE)
                return

            db.update_smoke(user_id, user["smokes"], 0)
            db.use_promo(user_id, code)
            bot.reply_to(
                message,
                "🎉 Бонус-код активовано!\n⏳ Час очікування скинуто.",
            )
            return

        bot.reply_to(message, "❌ Невідомий тип бонус-коду.")
