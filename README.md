# Price Monitor Bot

Бот для мониторинга цен на Ozon и Wildberries.

## Команды

- `/add <запрос>` — добавить запрос для мониторинга
- `/list` — список запросов
- `/delete <id>` — удалить запрос
- `/check <запрос>` — мгновенный парсинг
- `/help` — помощь

## Деплой на Railway

1. Создать репозиторий на GitHub, запушить код
2. Подключить репозиторий в Railway
3. Добавить переменные окружения:
   - `BOT_TOKEN` — токен от @BotFather
   - `DB_PATH` — `data/queries.db`

## Локальный запуск

```bash
pip install -r requirements.txt
export BOT_TOKEN="your_token"
python -m bot.main
# price-monitor
