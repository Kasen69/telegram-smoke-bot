"""Обробник команди /achievements — перегляд списку досягнень."""

from __future__ import annotations

import html
from typing import Any

from telebot import TeleBot
from telebot.types import Message

from game_data.achievements import ACHIEVEMENTS
from game_data.messages import REGISTER_REQUIRED_MESSAGE
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /achievements."""

    @bot.message_handler(commands=["achievements"])
    def achievements_command(message: Message) -> None:
        track_chat(db, message)

        user_id = message.from_user.id
        if db.get_user(user_id) is None:
            bot.reply_to(message, REGISTER_REQUIRED_MESSAGE)
            return

        unlocked_ids = {
            row["achievement_id"] for row in db.get_achievements(user_id)
        }

        lines = ["🏆 <b>Твої досягнення</b>\n"]
        unlocked_count = 0

        for achievement_id, achievement in ACHIEVEMENTS.items():
            is_unlocked = achievement_id in unlocked_ids
            if is_unlocked:
                unlocked_count += 1

            icon = "✅" if is_unlocked else "🔒"
            name = html.escape(achievement["name"])
            description = html.escape(achievement["description"])
            lines.append(f"{icon} {name}\n└ {description}\n")

        lines.append(
            f"🏆 Відкрито: <b>{unlocked_count}/{len(ACHIEVEMENTS)}</b>"
        )
        bot.reply_to(message, "\n".join(lines), parse_mode="HTML")
