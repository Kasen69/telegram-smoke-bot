"""Точка входу для запуску Telegram-бота «Перекурчик»."""

from __future__ import annotations

import logging
import time

import telebot

from config import ADMIN_ID, require_token
import database.database as db
from handlers import register_handlers
from services.ai_service import create_ai_service

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def create_bot() -> telebot.TeleBot:
    """Ініціалізує базу даних, екземпляр бота та реєструє обробники."""
    token = require_token()
    db.create_table()
    awarded = db.migrate_top_chronometer()
    if awarded:
        logger.info(
            "Міграція Топ-3: видано «Кишеньковий хронометр» %d гравцям (%s).",
            len(awarded),
            awarded,
        )

    ai_service = create_ai_service()
    if not ai_service.is_enabled:
        logger.info("GEMINI_API_KEY не заданий — ШІ-функція /ask тимчасово вимкнена.")

    bot = telebot.TeleBot(token)
    register_handlers(bot, db, ADMIN_ID, ai_service=ai_service)
    return bot


def main() -> None:
    """Запускає нескінченний цикл polling із автоматичним перезапуском при збоях."""
    bot = create_bot()

    while True:
        try:
            logger.info("Бот запущений...")
            bot.infinity_polling(timeout=30, long_polling_timeout=10)
        except KeyboardInterrupt:
            logger.info("Зупинка бота за запитом користувача.")
            break
        except Exception as exc:
            logger.exception("Помилка polling: %s. Перезапуск через 5 секунд...", exc)
            time.sleep(5)


if __name__ == "__main__":
    main()
