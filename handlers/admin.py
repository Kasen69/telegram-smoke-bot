"""Обробник команди /admin — адмін-статистика бота."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from handlers.common import is_admin


def register(bot: TeleBot, db: Any, admin_id: int) -> None:
    """Реєструє команду /admin."""

    @bot.message_handler(commands=["admin"])
    def admin_command(message: Message) -> None:
        if not is_admin(message, admin_id):
            return

        users = db.get_users_count()
        private_chats = db.get_private_chats_count()
        groups = db.get_group_chats_count()

        bot.reply_to(
            message,
            f"📊 Статистика бота\n\n"
            f"👥 Користувачів: {users}\n"
            f"👤 Особистих чатів: {private_chats}\n"
            f"👥 Груп: {groups}",
        )
