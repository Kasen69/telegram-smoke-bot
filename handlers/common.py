"""Спільні допоміжні функції для обробників команд."""

from __future__ import annotations

import sqlite3
from typing import Any

from telebot.types import Message


def get_username(message: Message) -> str:
    """Повертає відображуване ім'я користувача Telegram."""
    if message.from_user and message.from_user.first_name:
        return message.from_user.first_name
    return "Без імені"


def track_chat(db: Any, message: Message) -> None:
    """Реєструє чат у базі даних для статистики."""
    db.add_chat(message.chat.id, message.chat.type)


def ensure_user(db: Any, message: Message) -> sqlite3.Row:
    """Реєструє користувача за потреби, оновлює ім'я та повертає запис із БД."""
    user_id = message.from_user.id
    username = get_username(message)

    if db.get_user(user_id) is None:
        db.add_user(user_id, username)

    db.update_username(user_id, username)
    user = db.get_user(user_id)
    assert user is not None
    return user


def is_admin(message: Message, admin_id: int) -> bool:
    """Перевіряє, чи є автор повідомлення адміністратором бота."""
    return bool(admin_id and message.from_user and message.from_user.id == admin_id)
