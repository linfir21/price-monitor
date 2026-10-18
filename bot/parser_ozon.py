"""Парсер Ozon через Scrape.do API."""
import os
import urllib.parse
import requests
from typing import List, Dict
from bs4 import BeautifulSoup


SCRAPEDO_TOKEN = os.getenv("SCRAPEDO_TOKEN", "")


def parse_ozon_sync(query: str, limit: int = 20) -> List[Dict]:
    if not SCRAPEDO_TOKEN:
        print("Ozon: SCRAPEDO_TOKEN not set")
        return []
    
    target_url = f"https://www.ozon.ru/search/?text={query.replace(' ', '+')}&from_global=true"
    encoded_url = urllib.parse.quote(target_url, safe='')
    
    api_url = f"https://api.scrape.do/?token={SCRAPEDO_TOKEN}&url={encoded_url}&render=true&customWait=3000"
    
    try:
        response = requests.get(api_url, timeout=60)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"Ozon Scrape.do error: {e}")
        return []
    
    soup = BeautifulSoup(response.text, 'html.parser')
    results = []
    
    # Пробуем найти JSON в скриптах (window.__NUXT__)
    scripts = soup.find_all("script")
    for script in scripts:
        text = script.string or ""
        if "window.__NUXT__" in text:
            try:
                start = text.find("window.__NUXT__=") + len("window.__NUXT__=")
                json_str = text[start:]
                if json_str.endswith(";"):
                    json_str = json_str[:-1]
                
                import json
                data = json.loads(json_str)
                items = data.get("data", [{}])[0].get("catalog", {}).get("items", [])
                
                for item in items[:limit]:
                    title = item.get("title", "") or item.get("name", "Без названия")
                    price_info = item.get("price", {}) or item.get("cellTrackingInfo", {}).get("price", {})
                    price = price_info.get("price", 0) if isinstance(price_info, dict) else 0
                    seller_info = item.get("seller", {})
                    seller = seller_info.get("name", "Ozon") if isinstance(seller_info, dict) else "Ozon"
                    product_id = item.get("id", "")
                    url = f"https://www.ozon.ru/product/{product_id}/" if product_id else ""
                    
                    if title:
                        results.append({
                            "name": title,
                            "price": float(price),
                            "seller": seller,
                            "url": url,
                            "marketplace": "ozon",
                        })
                break
            except Exception as e:
                print(f"Ozon JSON parse error: {e}")
                continue
    
    # Fallback: DOM парсинг
    if not results:
        cards = soup.select("[data-widget='searchResultsV2'] a[href*='/product/']")
        if not cards:
            cards = soup.select("a[href*='/product/']")
        
        for card in cards[:limit]:
            try:
                href = card.get("href", "")
                if not href:
                    continue
                
                price_el = card.find(string=lambda text: text and "₽" in text)
                price_text = price_el.strip() if price_el else "0"
                price = 0
                try:
                    price = float(price_text.replace(" ", "").replace("₽", "").replace("\u202f", ""))
                except:
                    pass
                
                title = "Без названия"
                for tag in card.find_all(["span", "div"]):
                    text = tag.get_text(strip=True)
                    if len(text) > 20 and "₽" not in text:
                        title = text
                        break
                
                results.append({
                    "name": title[:100],
                    "price": price,
                    "seller": "Ozon",
                    "url": f"https://www.ozon.ru{href}" if href.startswith("/") else href,
                    "marketplace": "ozon",
                })
            except:
                continue
    
    seen = set()
    unique = []
    for r in results:
        if r["url"] and r["url"] not in seen and r["price"] > 0:
            seen.add(r["url"])
            unique.append(r)
    
    unique.sort(key=lambda x: x["price"])
    
    if not unique:
        print("Ozon: no products found.")

    return unique


async def parse_ozon(query: str, limit: int = 20) -> List[Dict]:
    """Асинхронная обёртка над синхронным парсингом Ozon."""
    import asyncio
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, parse_ozon_sync, query, limit)
