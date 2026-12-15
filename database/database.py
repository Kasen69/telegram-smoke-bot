"""Шар доступу до бази даних SQLite для Telegram-бота."""

from __future__ import annotations

from contextlib import contextmanager
import sqlite3
import time
from typing import Any, Iterator

from config import DB_PATH, POCKET_CHRONOMETER_TOP_RANK
from game_data.items import ITEMS, POCKET_CHRONOMETER_ID

DB_NAME = DB_PATH
TOP_CHRONOMETER_MIGRATION_NAME = "grant_pocket_chronometer_top3"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    """Контекстний менеджер для безпечної роботи з підключенням до SQLite."""
    conn = sqlite3.connect(
        DB_NAME,
        timeout=10,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_table() -> None:
    """Створює необхідні таблиці у базі даних та вмикає WAL-режим."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT NOT NULL,
                smokes INTEGER DEFAULT 0,
                last_smoke REAL DEFAULT 0
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS chats (
                chat_id INTEGER PRIMARY KEY,
                chat_type TEXT
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS promo_codes (
                code TEXT PRIMARY KEY,
                type TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS used_promos (
                user_id INTEGER,
                code TEXT,
                PRIMARY KEY (user_id, code)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS inventory (
                user_id INTEGER,
                item_id TEXT,
                amount INTEGER DEFAULT 1,
                PRIMARY KEY (user_id, item_id)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS user_achievements (
                user_id INTEGER,
                achievement_id TEXT,
                unlocked_at REAL,
                PRIMARY KEY (user_id, achievement_id)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY,
                applied_at REAL NOT NULL
            )
            """
        )


def add_user(user_id: int, username: str) -> None:
    """Додає нового користувача, якщо його ще немає в таблиці."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO users (user_id, username)
            VALUES (?, ?)
            """,
            (user_id, username),
        )


def get_user(user_id: int) -> sqlite3.Row | None:
    """Повертає запис користувача за його Telegram ID."""
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM users WHERE user_id = ?",
            (user_id,),
        )
        return cursor.fetchone()


def update_username(user_id: int, username: str) -> None:
    """Оновлює ім'я користувача."""
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE users
            SET username = ?
            WHERE user_id = ?
            """,
            (username, user_id),
        )


def update_smoke(user_id: int, smokes: int, last_smoke: float) -> None:
    """Оновлює лічильник перекурів та час останнього перекуру."""
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE users
            SET smokes = ?, last_smoke = ?
            WHERE user_id = ?
            """,
            (smokes, last_smoke, user_id),
        )


def get_top(limit: int = 10) -> list[sqlite3.Row]:
    """Повертає рейтинг користувачів за кількістю перекурів."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT user_id, username, smokes
            FROM users
            ORDER BY smokes DESC
            LIMIT ?
            """,
            (limit,),
        )
        return cursor.fetchall()


def import_from_json(data: dict[str, list[dict[str, Any]]]) -> None:
    """Імпортує користувачів зі словника (наприклад, з JSON-бекапу)."""
    with get_connection() as conn:
        for user in data["users"]:
            conn.execute(
                """
                INSERT OR REPLACE INTO users (user_id, username, smokes, last_smoke)
                VALUES (?, ?, ?, ?)
                """,
                (
                    user["user_id"],
                    user["username"],
                    user["smokes"],
                    user["last_smoke"],
                ),
            )


def get_users_count() -> int:
    """Повертає загальну кількість зареєстрованих користувачів."""
    with get_connection() as conn:
        cursor = conn.execute("SELECT COUNT(*) FROM users")
        return int(cursor.fetchone()[0])


def get_user_rank(user_id: int) -> int:
    """Повертає позицію користувача в загальному рейтингу."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT COUNT(*) + 1
            FROM users
            WHERE smokes > (
                SELECT smokes
                FROM users
                WHERE user_id = ?
            )
            """,
            (user_id,),
        )
        return int(cursor.fetchone()[0])


def add_chat(chat_id: int, chat_type: str) -> None:
    """Зберігає чат у базі даних для статистики."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO chats (chat_id, chat_type)
            VALUES (?, ?)
            """,
            (chat_id, chat_type),
        )


def get_private_chats_count() -> int:
    """Повертає кількість приватних чатів."""
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM chats WHERE chat_type = 'private'"
        )
        return int(cursor.fetchone()[0])


def get_group_chats_count() -> int:
    """Повертає кількість групових чатів та супергруп."""
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT COUNT(*) FROM chats WHERE chat_type IN ('group', 'supergroup')"
        )
        return int(cursor.fetchone()[0])


def add_promo(code: str, promo_type: str) -> None:
    """Створює або оновлює промокод."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO promo_codes (code, type)
            VALUES (?, ?)
            """,
            (code, promo_type),
        )


def get_promo(code: str) -> sqlite3.Row | None:
    """Повертає дані промокоду за його назвою."""
    with get_connection() as conn:
        cursor = conn.execute(
            "SELECT * FROM promo_codes WHERE code = ?",
            (code,),
        )
        return cursor.fetchone()


def get_all_promos() -> list[sqlite3.Row]:
    """Повертає список усіх промокодів."""
    with get_connection() as conn:
        cursor = conn.execute("SELECT code, type FROM promo_codes ORDER BY code")
        return cursor.fetchall()


def delete_promo(code: str) -> bool:
    """Видаляє промокод. Повертає True, якщо запис було видалено."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM promo_codes WHERE code = ?",
            (code,),
        )
        return cursor.rowcount > 0


def use_promo(user_id: int, code: str) -> None:
    """Позначає промокод як використаний користувачем."""
    with get_connection() as conn:
        conn.execute(
            """
            INSERT OR IGNORE INTO used_promos (user_id, code)
            VALUES (?, ?)
            """,
            (user_id, code),
        )


def is_promo_used(user_id: int, code: str) -> bool:
    """Перевіряє, чи користувач вже активував цей промокод."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT 1
            FROM used_promos
            WHERE user_id = ? AND code = ?
            """,
            (user_id, code),
        )
        return cursor.fetchone() is not None


def get_inventory(user_id: int) -> list[sqlite3.Row]:
    """Повертає всі предмети інвентарю користувача."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT item_id, amount
            FROM inventory
            WHERE user_id = ?
            ORDER BY item_id
            """,
            (user_id,),
        )
        return cursor.fetchall()


def has_item(user_id: int, item_id: str) -> bool:
    """Перевіряє, чи є в інвентарі користувача вказаний предмет."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT 1
            FROM inventory
            WHERE user_id = ? AND item_id = ? AND amount > 0
            """,
            (user_id, item_id),
        )
        return cursor.fetchone() is not None


def add_unique_item(user_id: int, item_id: str) -> bool:
    """Додає унікальний предмет (макс. 1 шт.). Повертає True, якщо видано вперше."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO inventory (user_id, item_id, amount)
            VALUES (?, ?, 1)
            """,
            (user_id, item_id),
        )
        return cursor.rowcount > 0


def add_item(user_id: int, item_id: str, amount: int = 1) -> None:
    """Додає вказану кількість предмета до інвентарю користувача з урахуванням ліміту."""
    if amount <= 0:
        return

    max_amount = ITEMS.get(item_id, {}).get("max_amount")
    if max_amount is not None:
        capped_amount = min(amount, max_amount)
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO inventory (user_id, item_id, amount)
                VALUES (?, ?, ?)
                ON CONFLICT(user_id, item_id)
                DO UPDATE SET amount = MIN(amount + excluded.amount, ?)
                """,
                (user_id, item_id, capped_amount, max_amount),
            )
        return

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO inventory (user_id, item_id, amount)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id, item_id)
            DO UPDATE SET amount = amount + excluded.amount
            """,
            (user_id, item_id, amount),
        )


def migrate_top_chronometer(limit: int = POCKET_CHRONOMETER_TOP_RANK) -> list[int]:
    """Одноразова міграція: видає «Кишеньковий хронометр» поточним лідерам Топ-3."""
    with get_connection() as conn:
        already_applied = conn.execute(
            "SELECT 1 FROM schema_migrations WHERE name = ?",
            (TOP_CHRONOMETER_MIGRATION_NAME,),
        ).fetchone()
        if already_applied is not None:
            return []

        top_rows = conn.execute(
            """
            SELECT user_id
            FROM users
            WHERE smokes > 0
            ORDER BY smokes DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        awarded_user_ids: list[int] = []
        for row in top_rows:
            user_id = int(row["user_id"])
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO inventory (user_id, item_id, amount)
                VALUES (?, ?, 1)
                """,
                (user_id, POCKET_CHRONOMETER_ID),
            )
            if cursor.rowcount > 0:
                awarded_user_ids.append(user_id)

        conn.execute(
            """
            INSERT INTO schema_migrations (name, applied_at)
            VALUES (?, ?)
            """,
            (TOP_CHRONOMETER_MIGRATION_NAME, time.time()),
        )
        return awarded_user_ids


def unlock_achievement(
    user_id: int,
    achievement_id: str,
    unlocked_at: float,
) -> bool:
    """Розблоковує досягнення. Повертає True, якщо воно відкрите вперше."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT OR IGNORE INTO user_achievements (user_id, achievement_id, unlocked_at)
            VALUES (?, ?, ?)
            """,
            (user_id, achievement_id, unlocked_at),
        )
        return cursor.rowcount > 0


def get_achievements(user_id: int) -> list[sqlite3.Row]:
    """Повертає список розблокованих досягнень користувача."""
    with get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT achievement_id, unlocked_at
            FROM user_achievements
            WHERE user_id = ?
            """,
            (user_id,),
        )
        return cursor.fetchall()
