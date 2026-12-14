"""CLI-утиліта для перегляду всіх промокодів."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.database import create_table, get_all_promos


def main() -> None:
    """Виводить список усіх промокодів у базі даних."""
    create_table()

    promos = get_all_promos()
    if not promos:
        print("Промокодів не знайдено.")
        return

    for promo in promos:
        print(f"{promo['code']} — {promo['type']}")


if __name__ == "__main__":
    main()
