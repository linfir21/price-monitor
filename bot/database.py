"""SQLite база данных."""
import sqlite3
import os
from typing import List, Dict, Optional
from datetime import datetime

DB_PATH = os.getenv("DB_PATH", "data/queries.db")


def init_db():
    """Создаёт таблицы, если их нет."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS queries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            query_text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    conn.commit()
    conn.close()


def add_query(user_id: int, query_text: str) -> int:
    """Добавляет запрос пользователя. Возвращает id."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO queries (user_id, query_text) VALUES (?, ?)",
        (user_id, query_text)
    )
    query_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return query_id


def get_user_queries(user_id: int) -> List[Dict]:
    """Возвращает все запросы пользователя."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, query_text, created_at FROM queries WHERE user_id = ? ORDER BY created_at",
        (user_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"id": row[0], "query_text": row[1], "created_at": row[2]}
        for row in rows
    ]


def delete_query(query_id: int, user_id: int) -> bool:
    """Удаляет запрос, если он принадлежит пользователю."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM queries WHERE id = ? AND user_id = ?",
        (query_id, user_id)
    )
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return deleted


def get_all_queries() -> List[Dict]:
    """Возвращает все запросы всех пользователей (для scheduler)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT user_id, query_text FROM queries"
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"user_id": row[0], "query_text": row[1]}
        for row in rows
    ]
