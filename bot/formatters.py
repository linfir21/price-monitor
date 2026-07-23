"""Форматирование сообщений для Telegram."""
from typing import List, Dict


def format_results(query: str, items: List[Dict]) -> str:
    """Форматирует результаты парсинга в сообщение для Telegram."""
    if not items:
        return f'❌ По запросу "{query}" ничего не найдено.'
    
    lines = [f"🔍 <b>{query}</b>\n"]
    
    for i, item in enumerate(items[:10], 1):
        marketplace = "🟣 WB" if item["marketplace"] == "wb" else "🔵 Ozon"
        price = f"{item['price']:,.0f}".replace(",", " ")
        name = item["name"][:60] + "..." if len(item["name"]) > 60 else item["name"]
        
        lines.append(
            f"{i}. {marketplace} | <b>{price} ₽</b>\n"
            f"   {name}\n"
            f"   👤 {item['seller']}\n"
            f"   🔗 <a href=\"{item['url']}\">Ссылка</a>\n"
        )
    
    return "\n".join(lines)
