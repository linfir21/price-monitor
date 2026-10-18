"""Парсер Wildberries через неофициальное API."""
import asyncio
import json
import time
from typing import List, Dict

import requests

from bot.config import WB_DOMAIN, WB_DEST_BY


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9",
    "Referer": "https://www.wildberries.ru/",
}

# Параметры запроса, которые WB ожидает для корректного ответа (RU)
RU_PARAMS = {
    "resultset": "catalog",
    "sort": "popular",
    "page": 1,
    "appType": 1,
    "curr": "rub",
    "spp": 30,
    "dest": "-1257786",  # Москва
}

# Кэш токена для wildberries.by: (token, expires_at)
_WB_BY_TOKEN_CACHE = {"token": None, "expires_at": 0}
_WB_BY_TOKEN_TTL = 1800  # 30 минут


def _extract_price(item: dict) -> float:
    """Извлекает цену товара из структуры WB."""
    price = 0
    sizes = item.get("sizes") or []
    if sizes and isinstance(sizes, list) and sizes[0].get("price"):
        price = sizes[0]["price"].get("product", 0) / 100
    if not price:
        price_kopecks = item.get("salePriceU") or item.get("priceU", 0)
        price = price_kopecks / 100 if price_kopecks else 0
    return price


def _parse_products(products: List[dict], limit: int, domain: str = "ru") -> List[Dict]:
    """Преобразует сырые товары WB в единый формат."""
    result = []
    base_url = "https://www.wildberries.by" if domain == "by" else "https://www.wildberries.ru"
    for item in products[:limit]:
        price = _extract_price(item)
        product_id = item.get("id")
        product_url = f"{base_url}/catalog/{product_id}/detail.aspx" if product_id else ""

        result.append({
            "name": item.get("name", "Без названия"),
            "price": price,
            "seller": item.get("brand", "Неизвестно"),
            "url": product_url,
            "marketplace": "wb",
        })

    result.sort(key=lambda x: x["price"])
    return result


def _fetch_wb_ru_sync(query: str, limit: int) -> List[Dict]:
    """Синхронный парсинг Wildberries Russia."""
    url = "https://search.wb.ru/exactmatch/ru/common/v4/search"
    params = {**RU_PARAMS, "query": query, "limit": limit}

    last_exception = None
    for attempt in range(3):
        try:
            response = requests.get(url, headers=HEADERS, params=params, timeout=15)
            if response.status_code == 429:
                sleep_time = 2 ** attempt
                print(f"WB RU rate limited (429), retrying in {sleep_time}s...")
                time.sleep(sleep_time)
                continue
            response.raise_for_status()
            data = response.json()
            break
        except (requests.RequestException, json.JSONDecodeError) as e:
            last_exception = e
            print(f"WB RU request error (attempt {attempt + 1}/3): {e}")
            time.sleep(1)
    else:
        print(f"WB RU parse failed after retries: {last_exception}")
        return []

    products = []
    if isinstance(data, dict):
        products = data.get("data", {}).get("products", []) or data.get("products", [])

    if not products:
        print(f"WB RU: no products found for query '{query}'")
        return []

    return _parse_products(products, limit, domain="ru")


async def _fetch_wb_ru(query: str, limit: int) -> List[Dict]:
    """Асинхронная обёртка над синхронным парсингом RU."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _fetch_wb_ru_sync, query, limit)


async def _get_wb_by_token() -> str:
    """Получает/обновляет токен для wildberries.by через Playwright."""
    now = time.time()
    if _WB_BY_TOKEN_CACHE["token"] and _WB_BY_TOKEN_CACHE["expires_at"] > now:
        return _WB_BY_TOKEN_CACHE["token"]

    print("WB BY: fetching token via Playwright...")
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            viewport={"width": 1920, "height": 1080},
            locale="ru-RU",
        )
        page = await context.new_page()
        await page.goto("https://www.wildberries.by/", wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(3000)

        cookies = await context.cookies()
        token = None
        for c in cookies:
            if c["name"] == "x_wbaas_token":
                token = c["value"]
                break

        await browser.close()

    if not token:
        raise RuntimeError("WB BY: failed to obtain x_wbaas_token")

    _WB_BY_TOKEN_CACHE["token"] = token
    _WB_BY_TOKEN_CACHE["expires_at"] = now + _WB_BY_TOKEN_TTL
    print("WB BY: token obtained")
    return token


def _fetch_wb_by_sync(query: str, limit: int, token: str) -> List[Dict]:
    """Синхронный API-запрос к wildberries.by."""
    url = "https://www.wildberries.by/__internal/u-search/exactmatch/sng/common/v18/search"
    session = requests.Session()
    session.cookies.set("x_wbaas_token", token, domain=".wildberries.by", path="/")

    params = {
        "ab_testing": "false",
        "appType": 1,
        "curr": "byn",
        "dest": WB_DEST_BY,
        "lang": "ru",
        "locale": "by",
        "query": query,
        "resultset": "catalog",
        "sort": "popular",
        "page": 1,
        "limit": limit,
    }

    try:
        response = session.get(url, headers=HEADERS, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except Exception as e:
        print(f"WB BY API error: {e}")
        return None  # сигнал о необходимости обновить токен

    products = []
    if isinstance(data, dict):
        products = data.get("data", {}).get("products", []) or data.get("products", [])

    if not products:
        print(f"WB BY: no products found for query '{query}'")
        return []

    return _parse_products(products, limit, domain="by")


async def _fetch_wb_by(query: str, limit: int) -> List[Dict]:
    """Парсит Wildberries Belarus."""
    token = await _get_wb_by_token()

    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, _fetch_wb_by_sync, query, limit, token)

    if result is None:
        # Токен протух — сбросим кэш и попробуем ещё раз
        _WB_BY_TOKEN_CACHE["token"] = None
        token = await _get_wb_by_token()
        result = await loop.run_in_executor(None, _fetch_wb_by_sync, query, limit, token)
        if result is None:
            return []

    return result


async def parse_wb(query: str, limit: int = 20) -> List[Dict]:
    """Парсит Wildberries в зависимости от настроенного региона."""
    if WB_DOMAIN == "by":
        return await _fetch_wb_by(query, limit)
    return await _fetch_wb_ru(query, limit)
