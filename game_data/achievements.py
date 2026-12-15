"""Конфігурація досягнень користувачів."""

from __future__ import annotations

from typing import TypedDict


class AchievementInfo(TypedDict):
    """Опис одного досягнення."""

    name: str
    description: str
    smokes: int


ACHIEVEMENTS: dict[str, AchievementInfo] = {
    "first_smoke": {
        "name": "🚬 Перший пішов",
        "description": "Зробити свій перший перекур",
        "smokes": 1,
    },
    "sixty_seven_smokes": {
        "name": "⁶⁷",
        "description": "P.S. для Поліни 🫡",
        "smokes": 67,
    },
    "hundred_smokes": {
        "name": "💨 Соточка",
        "description": "Зробити 100 перекурів",
        "smokes": 100,
    },
    "three_hundred_smokes": {
        "name": "🔥 Клуб 300",
        "description": "Зробити 300 перекурів",
        "smokes": 300,
    },
    "thousand_smokes": {
        "name": "☠️ Легенда перекурів",
        "description": "Зробити 1000 перекурів",
        "smokes": 1000,
    },
}
