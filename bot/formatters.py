"""Форматирование сообщений для Telegram."""
from typing import List, Dict


def _currency_for_item(item: Dict) -> str:
    """Определяет валюту по URL товара."""
    url = item.get("url", "")
    if "wildberries.by" in url:
        return "Br"
    return "₽"


def format_results(query: str, items: List[Dict]) -> str:
    """Форматирует результаты парсинга в сообщение для Telegram."""
    if not items:
        return (
            f'❌ По запросу "{query}" ничего не найдено.\n\n'
            f'Возможные причины:\n'
            f'• товары временно отсутствуют;\n'
            f'• маркетплейс временно недоступен или заблокировал парсер — попробуйте позже.'
        )
    
    lines = [f"🔍 <b>{query}</b>\n"]
    
    for i, item in enumerate(items[:10], 1):
        marketplace = "🟣 WB" if item["marketplace"] == "wb" else "🔵 Ozon"
        price = f"{item['price']:,.0f}".replace(",", " ")
        currency = _currency_for_item(item)
        name = item["name"][:60] + "..." if len(item["name"]) > 60 else item["name"]
        
        lines.append(
            f"{i}. {marketplace} | <b>{price} {currency}</b>\n"
            f"   {name}\n"
            f"   👤 {item['seller']}\n"
            f"   🔗 <a href=\"{item['url']}\">Ссылка</a>\n"
        )
    
    return "\n".join(lines)


def format_price_changes(query: str, changes: List[Dict]) -> str:
    """Форматирует сообщение об изменениях цен."""
    if not changes:
        return None
    
    lines = [f"📊 <b>{query}</b> — изменения цен:\n"]
    
    for ch in changes[:15]:  # ограничим 15 товарами
        direction = ch["direction"]
        
        if direction == "down":
            emoji = "🟢⬇️"
            old = f"{ch['old_price']:,.0f}".replace(",", " ")
            new = f"{ch['new_price']:,.0f}".replace(",", " ")
            pct = abs(ch["change_percent"])
            lines.append(
                f"{emoji} <b>Снижение на {pct:.0f}%</b>\n"
                f"   {ch['name'][:55]}...\n"
                f"   {old} ₽ → <b>{new} ₽</b>\n"
                f"   🔗 <a href=\"{ch['url']}\">Ссылка</a>\n"
            )
        
        elif direction == "up":
            emoji = "🔴⬆️"
            old = f"{ch['old_price']:,.0f}".replace(",", " ")
            new = f"{ch['new_price']:,.0f}".replace(",", " ")
            pct = ch["change_percent"]
            lines.append(
                f"{emoji} <b>Повышение на {pct:.0f}%</b>\n"
                f"   {ch['name'][:55]}...\n"
                f"   {old} ₽ → <b>{new} ₽</b>\n"
                f"   🔗 <a href=\"{ch['url']}\">Ссылка</a>\n"
            )
        
        elif direction == "new":
            emoji = "🆕"
            new = f"{ch['new_price']:,.0f}".replace(",", " ")
            lines.append(
                f"{emoji} <b>Новый товар</b>\n"
                f"   {ch['name'][:55]}...\n"
                f"   Цена: <b>{new} ₽</b>\n"
                f"   🔗 <a href=\"{ch['url']}\">Ссылка</a>\n"
            )
        
        elif direction == "removed":
            emoji = "🚫"
            old = f"{ch['old_price']:,.0f}".replace(",", " ")
            lines.append(
                f"{emoji} <b>Товар пропал</b>\n"
                f"   {ch['name'][:55]}...\n"
                f"   Было: {old} ₽\n"
            )
    
    return "\n".join(lines)


def format_item_history(url: str, history: List[Dict]) -> str:
    """Форматирует историю цен конкретного товара."""
    if not history:
        return "📭 История по этому товару не найдена."
    
    name = history[0]["name"]
    lines = [f"📈 <b>{name[:60]}</b>\n"]
    
    for h in history:
        price = f"{h['price']:,.0f}".replace(",", " ")
        mp = "🟣 WB" if h["marketplace"] == "wb" else "🔵 Ozon"
        date = h["created_at"][:16]  # YYYY-MM-DD HH:MM
        lines.append(f"{date} | {mp} | <b>{price} ₽</b>")
    
    return "\n".join(lines)
