
import sqlite3
from datetime import datetime

DB_NAME = "inventory.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row  
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()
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
            last_updated TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def add_item(name, category, quantity, unit, location, notes):
    conn = get_connection()
    cursor = conn.cursor()
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    cursor.execute(
        """
        INSERT INTO items (name, category, quantity, unit, location, notes, last_updated)
        VALUES (?, ?, ?, ?, ?, ?, ?)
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
        WHERE name LIKE ? OR category LIKE ? OR location LIKE ?
        ORDER BY name COLLATE NOCASE
        """,
        (pattern, pattern, pattern),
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
