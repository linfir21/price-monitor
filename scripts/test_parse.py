"""Скрипт для локальной проверки парсеров без запуска Telegram-бота.

Примеры запуска:
    python -m scripts.test_parse "наушники sony"
    python scripts/test_parse.py "iphone 15"
"""
import argparse
import asyncio
import sys
from pathlib import Path

# На случай, если консоль Windows не в UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

# Добавляем корень проекта в sys.path, если скрипт запущен напрямую
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from bot.parser_wb import parse_wb
from bot.parser_ozon import parse_ozon
from bot.formatters import format_results


async def main():
    parser = argparse.ArgumentParser(description="Проверка парсеров Ozon и Wildberries")
    parser.add_argument("query", help="Поисковый запрос")
    parser.add_argument(
        "--limit",
        type=int,
        default=10,
        help="Сколько товаров выводить в итоговом сообщении (по умолчанию 10)",
    )
    args = parser.parse_args()

    print(f"Запрос: {args.query}")
    print("Парсим Wildberries...")
    wb_items = await parse_wb(args.query)
    print(f"  Найдено: {len(wb_items)}")

    print("Парсим Ozon...")
    ozon_items = await parse_ozon(args.query)
    print(f"  Найдено: {len(ozon_items)}")

    all_items = wb_items + ozon_items
    all_items.sort(key=lambda x: x["price"])

    message = format_results(args.query, all_items)

    print("\n" + "=" * 60)
    print(message)
    print("=" * 60)
    print(f"\nВсего товаров: {len(all_items)} (показано до {args.limit})")
    print("\nЕсли сообщение выше отображается кракозябрами — включи UTF-8 в консоли:")
    print("  [Console]::OutputEncoding = [System.Text.Encoding]::UTF8")
    print("  chcp 65001")


if __name__ == "__main__":
    asyncio.run(main())
