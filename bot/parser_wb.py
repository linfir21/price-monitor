"""Парсер Wildberries через неофициальное API."""
import requests
import json
from typing import List, Dict


HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Origin": "https://www.wildberries.ru",
    "Referer": "https://www.wildberries.ru/",
    "Connection": "keep-alive",
    "Sec-Fetch-Dest": "empty",
    "Sec-Fetch-Mode": "cors",
    "Sec-Fetch-Site": "cross-site",
}


def parse_wb(query: str, limit: int = 20) -> List[Dict]:
    url = "https://search.wb.ru/exactmatch/ru/common/v4/search"
    
    params = {
        "query": query,
        "resultset": "catalog",
        "limit": limit,
        "sort": "popular",
        "page": 1,
    }
    
    try:
        response = requests.get(url, headers=HEADERS, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, json.JSONDecodeError) as e:
        print(f"WB parse error: {e}")
        return []
    
    products = data.get("data", {}).get("products", [])
    result = []
    
    for item in products:
        price_kopecks = item.get("salePriceU") or item.get("priceU", 0)
        price = price_kopecks / 100 if price_kopecks else 0
        product_id = item.get("id")
        product_url = f"https://www.wildberries.ru/catalog/{product_id}/detail.aspx" if product_id else ""
        
        result.append({
            "name": item.get("name", "Без названия"),
            "price": price,
            "seller": item.get("brand", "Неизвестно"),
            "url": product_url,
            "marketplace": "wb",
        })
    
    result.sort(key=lambda x: x["price"])
    return result
