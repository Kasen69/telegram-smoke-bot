"""Обробник команди /smoke — підрахунок перекурів, досягнення та рідкісні дропи."""

from __future__ import annotations

import html
import random
import time
from typing import Any

from telebot import TeleBot
from telebot.types import Message

from config import COOLDOWN, GOLDEN_CIGARETTE_CHANCE
from data.achievements import ACHIEVEMENTS
from data.messages import (
    GOLDEN_CIGARETTE_DROP_MESSAGE,
    THOUSAND_SMOKES_ACHIEVEMENT_MESSAGE,
)
from handlers.common import ensure_user, get_username, track_chat


def _format_wait_time(remaining_seconds: int) -> str:
    """Форматує залишок часу очікування у зручний для читання вигляд."""
    if remaining_seconds >= 300:
        return f"{remaining_seconds // 60} хв"

    minutes, seconds = divmod(remaining_seconds, 60)
    if minutes > 0:
        return f"{minutes} хв {seconds} сек"
    return f"{seconds} сек"


def _check_achievements(
    bot: TeleBot,
    db: Any,
    message: Message,
    user_id: int,
    smoke_count: int,
    current_time: float,
) -> None:
    """Перевіряє та розблоковує досягнення за досягнуту кількість перекурів."""
    for achievement_id, achievement in ACHIEVEMENTS.items():
        if smoke_count < achievement["smokes"]:
            continue

        unlocked = db.unlock_achievement(user_id, achievement_id, current_time)
        if not unlocked:
            continue

        if achievement_id == "thousand_smokes":
            bot.reply_to(
                message,
                THOUSAND_SMOKES_ACHIEVEMENT_MESSAGE,
                parse_mode="HTML",
            )
        else:
            name = html.escape(achievement["name"])
            description = html.escape(achievement["description"])
            bot.reply_to(
                message,
                f"🏆 <b>НОВЕ ДОСЯГНЕННЯ!</b>\n\n{name}\n{description}",
                parse_mode="HTML",
            )


def _try_drop_golden_cigarette(
    bot: TeleBot,
    db: Any,
    message: Message,
    user_id: int,
) -> None:
    """Розігрує шанс випадіння рідкісного предмета після перекуру."""
    if random.random() >= GOLDEN_CIGARETTE_CHANCE:
        return

    db.add_item(user_id, "golden_cigarette", 1)
    bot.reply_to(
        message,
        GOLDEN_CIGARETTE_DROP_MESSAGE,
        parse_mode="HTML",
    )


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /smoke."""

    @bot.message_handler(commands=["smoke"])
    def smoke_command(message: Message) -> None:
        track_chat(db, message)

        user_id = message.from_user.id
        username = get_username(message)
        user = ensure_user(db, message)
        current_time = time.time()
        elapsed = current_time - user["last_smoke"]

        if elapsed < COOLDOWN:
            wait_time = _format_wait_time(int(COOLDOWN - elapsed))
            bot.reply_to(
                message,
                f"❌ {username}, ще рано.\n⏳ Зачекай приблизно {wait_time}.",
            )
            return

        new_count = user["smokes"] + 1
        db.update_smoke(user_id, new_count, current_time)

        bot.reply_to(
            message,
            f"✅ {username}, ти покурив!\n🚬 Всього перекурів: {new_count}",
        )

        _check_achievements(bot, db, message, user_id, new_count, current_time)
        _try_drop_golden_cigarette(bot, db, message, user_id)
