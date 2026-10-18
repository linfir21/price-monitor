"""Конфигурация проекта. Переменные окружения."""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
SCRAPEDO_TOKEN = os.getenv("SCRAPEDO_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]

DB_PATH = os.getenv("DB_PATH", "data/queries.db")

RUN_SCHEDULER = os.getenv("RUN_SCHEDULER", "true").lower() == "true"
SCHEDULE_HOURS = [
    int(x) for x in os.getenv("SCHEDULE_HOURS", "9,21").split(",") if x.strip()
]
SCHEDULE_MINUTE = int(os.getenv("SCHEDULE_MINUTE", "0"))

# Регион Wildberries: "ru" (Россия) или "by" (Беларусь, цены в BYN)
WB_DOMAIN = os.getenv("WB_DOMAIN", "ru")
# ID региона (города/склада) для Wildberries BY. По умолчанию -8139704 (Минск)
WB_DEST_BY = os.getenv("WB_DEST_BY", "-8139704")

WB_LIMIT = 20
OZON_LIMIT = 20
