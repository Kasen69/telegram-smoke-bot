"""Обробник команди /inventory — перегляд інвентарю користувача."""

from __future__ import annotations

from typing import Any

from telebot import TeleBot
from telebot.types import Message

from game_data.items import ITEMS
from handlers.common import track_chat


def register(bot: TeleBot, db: Any) -> None:
    """Реєструє команду /inventory."""

    @bot.message_handler(commands=["inventory"])
    def inventory_command(message: Message) -> None:
        track_chat(db, message)

        items = db.get_inventory(message.from_user.id)
        if not items:
            bot.reply_to(message, "🎒 Інвентар порожній.")
            return

        lines = ["🎒 Твій інвентар\n"]
        for item in items:
            info = ITEMS.get(item["item_id"])
            if info is None:
                continue
            if info.get("item_type") == "passive":
                lines.append(f"{info['name']} ×{item['amount']} (пасивний)")
                lines.append(f"└ {info['description']}")
            else:
                lines.append(f"{info['name']} ×{item['amount']}")

        if len(lines) == 1:
            bot.reply_to(message, "🎒 Інвентар порожній.")
            return

        bot.reply_to(message, "\n".join(lines))
