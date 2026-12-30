import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "inventory.db")


def get_connection():
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            quantity INTEGER NOT NULL DEFAULT 0,
            unit TEXT,
            location TEXT,
            notes TEXT,
            last_updated TEXT,
            status TEXT NOT NULL DEFAULT 'Disponible',
            borrowed_room TEXT,
            damage_note TEXT
        )
        """
    )

    existing_columns = [row["name"] for row in cursor.execute("PRAGMA table_info(items)").fetchall()]
    if "status" not in existing_columns:
        cursor.execute("ALTER TABLE items ADD COLUMN status TEXT NOT NULL DEFAULT 'Disponible'")
    if "borrowed_room" not in existing_columns:
        cursor.execute("ALTER TABLE items ADD COLUMN borrowed_room TEXT")
    if "damage_note" not in existing_columns:
        cursor.execute("ALTER TABLE items ADD COLUMN damage_note TEXT")

    cursor.execute("UPDATE items SET status = 'Disponible' WHERE status = 'Available'")
    cursor.execute("UPDATE items SET status = 'Emprunté' WHERE status = 'Borrowed'")

    conn.commit()
    conn.close()


def add_item(name, category, quantity, unit, location, notes):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        INSERT INTO items (name, category, quantity, unit, location, notes, last_updated, status, borrowed_room, damage_note)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'Disponible', NULL, NULL)
        """,
        (name, category, quantity, unit, location, notes, now),
    )
    conn.commit()
    conn.close()


def get_all_items():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM items ORDER BY name COLLATE NOCASE")
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_item_by_id(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    conn.close()
    return row


def search_items(keyword):
    conn = get_connection()
    cursor = conn.cursor()
    pattern = f"%{keyword}%"
    cursor.execute(
        """
        SELECT * FROM items
        WHERE name LIKE ?
           OR category LIKE ?
           OR location LIKE ?
           OR status LIKE ?
           OR borrowed_room LIKE ?
           OR damage_note LIKE ?
        ORDER BY name COLLATE NOCASE
        """,
        (pattern, pattern, pattern, pattern, pattern, pattern),
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def update_item(item_id, name, category, quantity, unit, location, notes):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET name = ?, category = ?, quantity = ?, unit = ?,
            location = ?, notes = ?, last_updated = ?
        WHERE id = ?
        """,
        (name, category, quantity, unit, location, notes, now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def update_quantity(item_id, new_quantity):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET quantity = ?, last_updated = ?
        WHERE id = ?
        """,
        (new_quantity, now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def delete_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM items WHERE id = ?", (item_id,))
    conn.commit()
    deleted = cursor.rowcount
    conn.close()
    return deleted


def borrow_item(item_id, borrowed_room):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET status = 'Emprunté',
            borrowed_room = ?,
            last_updated = ?
        WHERE id = ?
        """,
        (borrowed_room, now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def return_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET status = 'Disponible',
            borrowed_room = NULL,
            last_updated = ?
        WHERE id = ?
        """,
        (now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def get_borrowed_items():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT * FROM items
        WHERE status = 'Emprunté'
        ORDER BY borrowed_room COLLATE NOCASE, name COLLATE NOCASE
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return rows


def report_broken(item_id, damage_note):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET status = 'Cassé',
            borrowed_room = NULL,
            damage_note = ?,
            last_updated = ?
        WHERE id = ?
        """,
        (damage_note, now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def repair_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        UPDATE items
        SET status = 'Disponible',
            borrowed_room = NULL,
            damage_note = NULL,
            last_updated = ?
        WHERE id = ?
        """,
        (now, item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def get_broken_items():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT * FROM items
        WHERE status = 'Cassé'
        ORDER BY name COLLATE NOCASE
        """
    )
    rows = cursor.fetchall()
    conn.close()
    return rows
