"""Обработчики команд Telegram-бота."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.database import add_query, get_user_queries, delete_query, get_all_queries
from bot.parser_wb import parse_wb
from bot.parser_ozon import parse_ozon
from bot.formatters import format_results


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start."""
    await update.message.reply_text(
        "👋 Привет! Я бот для мониторинга цен на Ozon и Wildberries.\n\n"
        "Команды:\n"
        "/add <запрос> — добавить запрос для мониторинга\n"
        "/list — список твоих запросов\n"
        "/delete <номер> — удалить запрос\n"
        "/check <запрос> — проверить цены прямо сейчас\n"
        "/help — помощь"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help."""
    await update.message.reply_text(
        "📋 <b>Как пользоваться:</b>\n\n"
        "1. <code>/add наушники sony</code> — добавить запрос\n"
        "2. Бот будет присылать результаты 2 раза в день (9:00 и 21:00 UTC)\n"
        "3. <code>/list</code> — посмотреть свои запросы\n"
        "4. <code>/delete 3</code> — удалить запрос с id=3\n"
        "5. <code>/check наушники</code> — мгновенный парсинг\n\n"
        "Данные берутся с Ozon и Wildberries, сортируются по цене.",
        parse_mode="HTML"
    )


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /add — добавить запрос."""
    user_id = update.effective_user.id
    query_text = " ".join(context.args)
    
    if not query_text:
        await update.message.reply_text("❌ Укажи запрос. Пример: <code>/add наушники sony</code>", parse_mode="HTML")
        return
    
    query_id = add_query(user_id, query_text)
    await update.message.reply_text(
        f"✅ Запрос добавлен!\n"
        f"ID: <b>{query_id}</b>\n"
        f"Текст: <code>{query_text}</code>\n\n"
        f"Результаты будут приходить в 9:00 и 21:00 UTC.",
        parse_mode="HTML"
    )


async def list_queries(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /list — список запросов."""
    user_id = update.effective_user.id
    queries = get_user_queries(user_id)
    
    if not queries:
        await update.message.reply_text("📭 У тебя нет активных запросов.")
        return
    
    lines = ["📋 <b>Твои запросы:</b>\n"]
    for q in queries:
        lines.append(f"<b>{q['id']}</b>. {q['query_text']} (с {q['created_at']})")
    
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /delete — удалить запрос."""
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ID запроса. Пример: <code>/delete 3</code>", parse_mode="HTML")
        return
    
    try:
        query_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID должен быть числом.")
        return
    
    if delete_query(query_id, user_id):
        await update.message.reply_text(f"✅ Запрос #{query_id} удалён.")
    else:
        await update.message.reply_text("❌ Запрос не найден или не принадлежит тебе.")


async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /check — мгновенный парсинг."""
    query_text = " ".join(context.args)
    
    if not query_text:
        await update.message.reply_text("❌ Укажи запрос. Пример: <code>/check наушники sony</code>", parse_mode="HTML")
        return
    
    await update.message.reply_text(f"🔍 Ищу: <b>{query_text}</b>...", parse_mode="HTML")
    
    wb_items = parse_wb(query_text)  # sync
    ozon_items = await parse_ozon(query_text)  # async
    
    all_items = wb_items + ozon_items
    all_items.sort(key=lambda x: x["price"])
    
    message = format_results(query_text, all_items)
    await update.message.reply_text(message, parse_mode="HTML", disable_web_page_preview=True)


async def scheduled_parse(context: ContextTypes.DEFAULT_TYPE):
    """Фоновая задача: парсит все запросы и шлёт результаты."""
    queries = get_all_queries()
    
    for q in queries:
        user_id = q["user_id"]
        query_text = q["query_text"]
        
        wb_items = parse_wb(query_text)
        ozon_items = parse_ozon(query_text)
        
        all_items = wb_items + ozon_items
        all_items.sort(key=lambda x: x["price"])
        
        message = format_results(query_text, all_items)
        
        try:
            await context.bot.send_message(
                chat_id=user_id,
                text=message,
                parse_mode="HTML",
                disable_web_page_preview=True
            )
        except Exception as e:
            print(f"Failed to send to {user_id}: {e}")
