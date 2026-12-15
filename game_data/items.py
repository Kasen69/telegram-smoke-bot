"""Довідник колекційних предметів інвентарю."""

from __future__ import annotations

from typing import TypedDict


class _ItemInfoBase(TypedDict):
    """Обов'язкові поля опису предмета інвентарю."""

    name: str
    description: str
    rarity: str


class ItemInfo(_ItemInfoBase, total=False):
    """Опис одного предмета інвентарю."""

    item_type: str
    max_amount: int
    cooldown_reduction: int


POCKET_CHRONOMETER_ID = "pocket_chronometer"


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
    POCKET_CHRONOMETER_ID: {
        "name": "⏳ Кишеньковий хронометр",
        "description": (
            "Старовинний механізм із тріснутим склом, що злегка прискорює плин часу "
            "навколо власника. Зменшує час очікування (КД) на 5 хвилин."
        ),
        "rarity": "epic",
        "item_type": "passive",
        "max_amount": 1,
        "cooldown_reduction": 300,
    },
}
