"""Конфигурация проекта. Переменные окружения."""
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]

# Расписание парсинга (cron): 9:00 и 21:00 UTC
SCHEDULE_HOURS = [9, 21]

# Лимиты
WB_LIMIT = 20
OZON_LIMIT = 20
