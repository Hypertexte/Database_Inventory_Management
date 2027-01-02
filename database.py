import os
import sqlite3
from datetime import datetime

DB_NAME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory.db")
STATUT_DISPONIBLE = "Disponible"
STATUT_EMPRUNTE = "Emprunté"
STATUT_CASSE = "Cassé"


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def get_connection():
    conn = sqlite3.connect(DB_NAME, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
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
            last_updated TEXT,
            status TEXT NOT NULL DEFAULT 'Disponible',
            borrowed_room TEXT,
            damage_note TEXT
        )
        """
    )
    columns = {row[1] for row in cursor.execute("PRAGMA table_info(items)")}
    if "status" not in columns:
        cursor.execute("ALTER TABLE items ADD COLUMN status TEXT NOT NULL DEFAULT 'Disponible'")
    if "borrowed_room" not in columns:
        cursor.execute("ALTER TABLE items ADD COLUMN borrowed_room TEXT")
    if "damage_note" not in columns:
        cursor.execute("ALTER TABLE items ADD COLUMN damage_note TEXT")
    cursor.execute(
        "UPDATE items SET status = ? WHERE status IS NULL OR status NOT IN (?, ?, ?)",
        (STATUT_DISPONIBLE, STATUT_DISPONIBLE, STATUT_EMPRUNTE, STATUT_CASSE),
    )
    cursor.execute("UPDATE items SET borrowed_room = NULL WHERE status != ?", (STATUT_EMPRUNTE,))
    cursor.execute("UPDATE items SET damage_note = NULL WHERE status != ?", (STATUT_CASSE,))
    conn.commit()
    conn.close()


def add_item(name, category, quantity, unit, location, notes):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO items (name, category, quantity, unit, location, notes, last_updated, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, category, quantity, unit, location, notes, now(), STATUT_DISPONIBLE),
    )
    conn.commit()
    conn.close()


def get_all_items():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM items ORDER BY name COLLATE NOCASE").fetchall()
    conn.close()
    return rows


def get_item_by_id(item_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()
    return row


def search_items(keyword):
    conn = get_connection()
    pattern = f"%{keyword}%"
    rows = conn.execute(
        """
        SELECT * FROM items
        WHERE name LIKE ? OR category LIKE ? OR location LIKE ? OR notes LIKE ?
           OR status LIKE ? OR borrowed_room LIKE ? OR damage_note LIKE ?
        ORDER BY name COLLATE NOCASE
        """,
        (pattern, pattern, pattern, pattern, pattern, pattern, pattern),
    ).fetchall()
    conn.close()
    return rows


def update_item(item_id, name, category, quantity, unit, location, notes):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE items
        SET name = ?, category = ?, quantity = ?, unit = ?,
            location = ?, notes = ?, last_updated = ?
        WHERE id = ?
        """,
        (name, category, quantity, unit, location, notes, now(), item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def update_quantity(item_id, new_quantity):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE items SET quantity = ?, last_updated = ? WHERE id = ?",
        (new_quantity, now(), item_id),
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
    cursor.execute(
        """
        UPDATE items
        SET status = ?, borrowed_room = ?, damage_note = NULL, last_updated = ?
        WHERE id = ? AND status != ?
        """,
        (STATUT_EMPRUNTE, borrowed_room.strip(), now(), item_id, STATUT_CASSE),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def return_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE items
        SET status = ?, borrowed_room = NULL, last_updated = ?
        WHERE id = ? AND status = ?
        """,
        (STATUT_DISPONIBLE, now(), item_id, STATUT_EMPRUNTE),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def get_borrowed_items():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM items WHERE status = ? ORDER BY name COLLATE NOCASE",
        (STATUT_EMPRUNTE,),
    ).fetchall()
    conn.close()
    return rows


def report_broken(item_id, damage_note):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE items
        SET status = ?, damage_note = ?, borrowed_room = NULL, last_updated = ?
        WHERE id = ?
        """,
        (STATUT_CASSE, damage_note.strip(), now(), item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def repair_item(item_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        UPDATE items
        SET status = ?, damage_note = NULL, borrowed_room = NULL, last_updated = ?
        WHERE id = ?
        """,
        (STATUT_DISPONIBLE, now(), item_id),
    )
    conn.commit()
    updated = cursor.rowcount
    conn.close()
    return updated


def get_broken_items():
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM items WHERE status = ? ORDER BY name COLLATE NOCASE",
        (STATUT_CASSE,),
    ).fetchall()
    conn.close()
    return rows
