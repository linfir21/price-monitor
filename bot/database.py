"""SQLite база данных."""
import sqlite3
import os
from typing import List, Dict, Optional
from datetime import datetime

from bot.config import DB_PATH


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
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            seller TEXT NOT NULL DEFAULT 'Unknown',
            url TEXT NOT NULL,
            marketplace TEXT NOT NULL DEFAULT 'unknown',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (query_id) REFERENCES queries(id) ON DELETE CASCADE
        )
    """)
    
    # Индекс для быстрого поиска последних цен по запросу
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_price_history_query_created
        ON price_history(query_id, created_at)
    """)
    
    # Индекс для поиска по URL
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_price_history_url
        ON price_history(url, created_at)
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
        "SELECT id, user_id, query_text FROM queries"
    )
    rows = cursor.fetchall()
    conn.close()
    return [
        {"id": row[0], "user_id": row[1], "query_text": row[2]}
        for row in rows
    ]


def save_price_history(query_id: int, items: List[Dict]):
    """Сохраняет текущие цены товаров в историю."""
    if not items:
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    now = datetime.now().isoformat()
    for item in items:
        cursor.execute(
            """INSERT INTO price_history 
               (query_id, name, price, seller, url, marketplace, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                query_id,
                item.get("name", "Без названия"),
                float(item.get("price", 0)),
                item.get("seller", "Unknown"),
                item.get("url", ""),
                item.get("marketplace", "unknown"),
                now,
            ),
        )
    
    conn.commit()
    conn.close()


def get_latest_prices(query_id: int) -> Dict[str, Dict]:
    """Возвращает последние известные цены по URL для данного запроса.
    
    Returns:
        Словарь {url: {name, price, seller, marketplace, created_at}}
    """
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Находим время последнего снимка для этого query_id
    cursor.execute(
        "SELECT MAX(created_at) FROM price_history WHERE query_id = ?",
        (query_id,)
    )
    row = cursor.fetchone()
    if not row or not row[0]:
        conn.close()
        return {}
    
    latest_time = row[0]
    
    # Берём все записи из последнего снимка
    cursor.execute(
        """SELECT name, price, seller, url, marketplace, created_at
           FROM price_history
           WHERE query_id = ? AND created_at = ?""",
        (query_id, latest_time),
    )
    rows = cursor.fetchall()
    conn.close()
    
    return {
        row[3]: {
            "name": row[0],
            "price": row[1],
            "seller": row[2],
            "url": row[3],
            "marketplace": row[4],
            "created_at": row[5],
        }
        for row in rows
    }


def get_previous_prices(query_id: int) -> Dict[str, Dict]:
    """Возвращает цены из предпоследнего снимка (если есть)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Находим два последних уникальных времени снимка
    cursor.execute(
        """SELECT DISTINCT created_at FROM price_history 
           WHERE query_id = ? ORDER BY created_at DESC LIMIT 2""",
        (query_id,)
    )
    times = [r[0] for r in cursor.fetchall()]
    
    if len(times) < 2:
        conn.close()
        return {}
    
    prev_time = times[1]
    
    cursor.execute(
        """SELECT name, price, seller, url, marketplace, created_at
           FROM price_history
           WHERE query_id = ? AND created_at = ?""",
        (query_id, prev_time),
    )
    rows = cursor.fetchall()
    conn.close()
    
    return {
        row[3]: {
            "name": row[0],
            "price": row[1],
            "seller": row[2],
            "url": row[3],
            "marketplace": row[4],
            "created_at": row[5],
        }
        for row in rows
    }


def get_price_changes(query_id: int, threshold_percent: float = 5.0) -> List[Dict]:
    """Сравнивает последний и предпоследний снимки, возвращает значимые изменения.
    
    Returns:
        Список изменений с полями:
        - name, url, marketplace
        - old_price, new_price
        - change_percent, change_absolute
        - direction: 'up' | 'down' | 'new' | 'removed'
    """
    prev = get_previous_prices(query_id)
    curr = get_latest_prices(query_id)
    
    changes = []
    
    # Новые товары
    for url, item in curr.items():
        if url not in prev:
            changes.append({
                "name": item["name"],
                "url": url,
                "marketplace": item["marketplace"],
                "old_price": None,
                "new_price": item["price"],
                "change_percent": None,
                "change_absolute": None,
                "direction": "new",
            })
            continue
        
        old_price = prev[url]["price"]
        new_price = item["price"]
        
        if old_price == 0:
            continue
        
        change_pct = ((new_price - old_price) / old_price) * 100
        
        if abs(change_pct) >= threshold_percent:
            changes.append({
                "name": item["name"],
                "url": url,
                "marketplace": item["marketplace"],
                "old_price": old_price,
                "new_price": new_price,
                "change_percent": round(change_pct, 1),
                "change_absolute": round(new_price - old_price, 2),
                "direction": "down" if change_pct < 0 else "up",
            })
    
    # Удалённые товары
    for url, item in prev.items():
        if url not in curr:
            changes.append({
                "name": item["name"],
                "url": url,
                "marketplace": item["marketplace"],
                "old_price": item["price"],
                "new_price": None,
                "change_percent": None,
                "change_absolute": None,
                "direction": "removed",
            })
    
    # Сортируем: сначала снижения, потом новые, потом повышения
    order = {"down": 0, "new": 1, "up": 2, "removed": 3}
    changes.sort(key=lambda x: order[x["direction"]])
    
    return changes


def get_item_history(url: str, limit: int = 10) -> List[Dict]:
    """Возвращает историю цен конкретного товара по URL."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute(
        """SELECT name, price, seller, marketplace, created_at
           FROM price_history
           WHERE url = ?
           ORDER BY created_at DESC
           LIMIT ?""",
        (url, limit),
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "name": row[0],
            "price": row[1],
            "seller": row[2],
            "marketplace": row[3],
            "created_at": row[4],
        }
        for row in rows
    ]
