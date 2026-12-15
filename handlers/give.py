"""Обробник команди /give — видача предметів адміністратором."""

from __future__ import annotations

import html
from typing import Any

from telebot import TeleBot
from telebot.types import Message

from game_data.items import ITEMS
from handlers.common import is_admin


def _build_usage_text() -> str:
    """Формує підказку щодо використання команди та список доступних предметів."""
    items_list = "\n".join(
        f"• <code>{html.escape(item_id)}</code> — {html.escape(info['name'])}"
        for item_id, info in ITEMS.items()
    )
    return (
        "❌ <b>Використання:</b>\n"
        "<code>/give [ID користувача] [ID предмета] [кількість]</code>\n\n"
        f"📦 <b>Доступні предмети:</b>\n{items_list}"
    )


def register(bot: TeleBot, db: Any, admin_id: int) -> None:
    """Реєструє команду /give."""

    @bot.message_handler(commands=["give"])
    def give_command(message: Message) -> None:
        if not is_admin(message, admin_id):
            return

        usage_text = _build_usage_text()
        args = (message.text or "").split()

        if len(args) != 4:
            bot.reply_to(message, usage_text, parse_mode="HTML")
            return

        try:
            target_user_id = int(args[1])
            item_id = args[2].lower()
            amount = int(args[3])
        except ValueError:
            bot.reply_to(
                message,
                "❌ <b>Помилка:</b> ID та кількість повинні бути числами.",
                parse_mode="HTML",
            )
            return

        if item_id not in ITEMS:
            safe_item = html.escape(item_id)
            bot.reply_to(
                message,
                f"❌ <b>Помилка:</b> Предмета <code>{safe_item}</code> не існує.\n\n{usage_text}",
                parse_mode="HTML",
            )
            return

        if amount <= 0:
            bot.reply_to(
                message,
                "❌ <b>Помилка:</b> Кількість повинна бути більшою за 0.",
                parse_mode="HTML",
            )
            return

        item_info = ITEMS[item_id]
        item_name = html.escape(item_info["name"])
        max_amount = item_info.get("max_amount")

        if max_amount is not None:
            if amount > max_amount:
                bot.reply_to(
                    message,
                    f"❌ <b>Помилка:</b> Предмет <b>{item_name}</b> має ліміт "
                    f"<b>{max_amount} шт.</b> на одного гравця.",
                    parse_mode="HTML",
                )
                return

            if max_amount == 1 and db.has_item(target_user_id, item_id):
                bot.reply_to(
                    message,
                    f"ℹ️ Користувач <code>{target_user_id}</code> вже має "
                    f"<b>{item_name}</b> (максимум 1 шт.).",
                    parse_mode="HTML",
                )
                return

        db.add_item(target_user_id, item_id, amount)
        bot.reply_to(
            message,
            f"✅ Користувачу <code>{target_user_id}</code> успішно видано "
            f"<b>{item_name}</b> ({amount} шт.).",
            parse_mode="HTML",
        )
