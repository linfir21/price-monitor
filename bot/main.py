"""Точка входа. Запускает бота и планировщик."""
import signal
import sys

from telegram.ext import Application, CommandHandler

from bot.config import BOT_TOKEN, SCHEDULE_HOURS
from bot.database import init_db
from bot.handlers import start, help_cmd, add, list_queries, delete, check, scheduled_parse


def setup_scheduler(application: Application):
    """Настраивает APScheduler для запуска парсера по расписанию."""
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    import asyncio
    
    scheduler = BackgroundScheduler()
    
    def run_scheduled():
        """Запускает async scheduled_parse в новом event loop."""
        asyncio.run(scheduled_parse(application))
    
    for hour in SCHEDULE_HOURS:
        scheduler.add_job(
            run_scheduled,
            trigger=CronTrigger(hour=hour, minute=0),
            id=f"parse_{hour}",
            replace_existing=True,
        )
    
    scheduler.start()
    return scheduler


def main():
    """Главная функция. Синхронная точка входа."""
    if not BOT_TOKEN:
        print("ERROR: BOT_TOKEN not set!")
        sys.exit(1)
    
    init_db()
    print("Database initialized.")
    
    application = Application.builder().token(BOT_TOKEN).build()
    
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_cmd))
    application.add_handler(CommandHandler("add", add))
    application.add_handler(CommandHandler("list", list_queries))
    application.add_handler(CommandHandler("delete", delete))
    application.add_handler(CommandHandler("check", check))
    
    scheduler = setup_scheduler(application)
    
    def shutdown(signum, frame):
        print("Shutting down...")
        scheduler.shutdown()
    
    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)
    
    print("Bot started!")
    application.run_polling()


if __name__ == "__main__":
    main()
