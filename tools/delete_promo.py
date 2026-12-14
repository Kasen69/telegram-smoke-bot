"""CLI-утиліта для видалення промокоду."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.database import create_table, delete_promo


def main() -> None:
    """Інтерактивно видаляє промокод із бази даних."""
    create_table()

    code = input("Промокод для видалення: ").strip().upper()
    if not code:
        print("Помилка: промокод не може бути порожнім.")
        return

    if delete_promo(code):
        print(f"Промокод {code} видалено.")
    else:
        print(f"Промокод {code} не знайдено.")


if __name__ == "__main__":
    main()
