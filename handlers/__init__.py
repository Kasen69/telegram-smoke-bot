"""Реєстрація всіх обробників команд бота."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot

from handlers import (
    achievements,
    admin,
    ai,
    give,
    help as help_handler,
    info,
    inventory,
    misc,
    promo,
    smoke,
    start,
    support,
    top,
)
from services.ai_service import AIService, create_ai_service


def register_handlers(
    bot: TeleBot,
    db: Any,
    admin_id: int,
    ai_service: AIService | None = None,
) -> None:
    """Реєструє всі команди та обробники повідомлень у правильному порядку."""
    resolved_ai_service = ai_service if ai_service is not None else create_ai_service()

    start.register(bot, db)
    smoke.register(bot, db)
    info.register(bot, db)
    top.register(bot, db)
    promo.register(bot, db)
    inventory.register(bot, db)
    achievements.register(bot, db)
    help_handler.register(bot, db)
    support.register(bot, db)
    admin.register(bot, db, admin_id)
    give.register(bot, db, admin_id)
    ai.register(bot, db, resolved_ai_service)

    # Має реєструватися останнім, щоб не перехоплювати команди вище.
    misc.register(bot, db)
