"""CLI-утиліта для створення або оновлення промокоду."""

from __future__ import annotations

from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database.database import add_promo, create_table


def main() -> None:
    """Інтерактивно додає новий промокод до бази даних."""
    create_table()

    code = input("Промокод: ").strip().upper()
    if not code:
        print("Помилка: промокод не може бути порожнім.")
        return

    promo_type = input("Тип (напр. reset_cd): ").strip() or "reset_cd"
    add_promo(code, promo_type)
    print(f"Промокод {code} ({promo_type}) успішно створено!")


if __name__ == "__main__":
    main()
