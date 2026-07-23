"""Парсер Ozon через Playwright."""
import asyncio
import json
from typing import List, Dict
from playwright.async_api import async_playwright


async def _parse_ozon_async(query: str, limit: int = 20) -> List[Dict]:
    results = []
    api_data = []
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1920, "height": 1080},
        )
        page = await context.new_page()
        
        async def handle_route(route, request):
            if "search/v3" in request.url or "composer-api.bx" in request.url:
                try:
                    response = await route.fetch()
                    data = await response.json()
                    api_data.append(data)
                    await route.fulfill(response=response)
                    return
                except:
                    pass
            await route.continue_()
        
        await page.route("**/*", handle_route)
        
        try:
            search_url = f"https://www.ozon.ru/search/?text={query.replace(' ', '+')}"
            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)
            
            for data in api_data:
                items = []
                if "items" in data:
                    items = data["items"]
                elif "widgetStates" in data:
                    for key, value in data["widgetStates"].items():
                        if "searchResults" in key:
                            try:
                                widget_data = json.loads(value) if isinstance(value, str) else value
                                items = widget_data.get("items", [])
                            except:
                                pass
                
                for item in items[:limit]:
                    title = item.get("title", "") or item.get("name", "Без названия")
                    price_info = item.get("price", {}) or item.get("cellTrackingInfo", {}).get("price", {})
                    price = price_info.get("price", 0) if isinstance(price_info, dict) else 0
                    seller_info = item.get("seller", {})
                    seller = seller_info.get("name", "Ozon") if isinstance(seller_info, dict) else "Ozon"
                    product_id = item.get("id", "")
                    url = f"https://www.ozon.ru/product/{product_id}/" if product_id else ""
                    
                    results.append({
                        "name": title,
                        "price": float(price),
                        "seller": seller,
                        "url": url,
                        "marketplace": "ozon",
                    })
            
            if not results:
                cards = await page.query_selector_all("[data-testid='tile-grid'] a, [data-widget='searchResultsV2'] a")
                for card in cards[:limit]:
                    try:
                        href = await card.get_attribute("href") or ""
                        if not href or "/product/" not in href:
                            continue
                        price_el = await card.query_selector("text=/[0-9\\s]+\\s*₽/")
                        price_text = await price_el.inner_text() if price_el else "0"
                        price = float(price_text.replace(" ", "").replace("₽", "").replace("\u202f", "").replace(",", "."))
                        texts = await card.query_selector_all("span, div")
                        title = "Без названия"
                        for t in texts:
                            text = await t.inner_text()
                            if len(text) > 20 and "₽" not in text:
                                title = text.strip()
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
                        
        except Exception as e:
            print(f"Ozon parse error: {e}")
        
        finally:
            await browser.close()
    
    seen = set()
    unique = []
    for r in results:
        if r["url"] and r["url"] not in seen:
            seen.add(r["url"])
            unique.append(r)
    
    unique.sort(key=lambda x: x["price"])
    return unique


def parse_ozon(query: str, limit: int = 20) -> List[Dict]:
    return asyncio.run(_parse_ozon_async(query, limit))
