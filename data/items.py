"""Довідник колекційних предметів інвентарю."""

from __future__ import annotations

from typing import TypedDict


class ItemInfo(TypedDict):
    """Опис одного предмета інвентарю."""

    name: str
    description: str
    rarity: str


ITEMS: dict[str, ItemInfo] = {
    "medal": {
        "name": "🏅 Медаль за внесок",
        "description": "Нагорода за внесок у розвиток Перекурчика.",
        "rarity": "rare",
    },
    "last_cigarette": {
        "name": "🚬 Остання сигарета",
        "description": (
            "Символ останнього перекуру. "
            "Її отримують ті, хто вирішив залишити куріння позаду."
        ),
        "rarity": "epic",
    },
    "horned_frog": {
        "name": "🐸 Рогата жаба",
        "description": "Отримують підписники каналу гурту.",
        "rarity": "epic",
    },
    "golden_cigarette": {
        "name": "🚬 Золота сигарета",
        "description": (
            "Кажуть, вона випадає раз на тисячу перекурів. "
            "Курити її, мабуть, не варто."
        ),
        "rarity": "legendary",
    },
}
