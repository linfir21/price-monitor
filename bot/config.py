"""Конфигурация проекта. Переменные окружения."""
import os
from datetime import datetime, timezone

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x]

# Расписание парсинга (cron): 9:00 и 21:00 UTC
# SCHEDULE_HOURS = [9, 21]

# Для теста — запуск через 2 минуты от текущего времени
now = datetime.now(timezone.utc)
test_hour = now.hour
test_minute = (now.minute + 2) % 60
if test_minute < now.minute:
    test_hour = (test_hour + 1) % 24
SCHEDULE_HOURS = [test_hour]  # один запуск сегодня
TEST_MINUTE = test_minute

WB_LIMIT = 20
OZON_LIMIT = 20
