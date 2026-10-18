"""Обработчики команд Telegram-бота."""
from telegram import Update
from telegram.ext import ContextTypes

from bot.database import (
    add_query,
    get_user_queries,
    delete_query,
    get_all_queries,
    save_price_history,
    get_price_changes,
    get_item_history,
)
from bot.parser_wb import parse_wb
from bot.parser_ozon import parse_ozon
from bot.formatters import format_results, format_price_changes, format_item_history


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Привет! Я бот для мониторинга цен на Ozon и Wildberries.\n\n"
        "/add <запрос> — добавить запрос\n"
        "/list — список запросов\n"
        "/delete <номер> — удалить запрос\n"
        "/check <запрос> — проверить цены\n"
        "/help — помощь"
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📋 <b>Как пользоваться:</b>\n\n"
        "1. <code>/add наушники sony</code>\n"
        "2. Результаты в 9:00 и 21:00 UTC\n"
        "3. <code>/list</code> — твои запросы\n"
        "4. <code>/delete 3</code>\n"
        "5. <code>/check наушники</code>",
        parse_mode="HTML"
    )


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    query_text = " ".join(context.args)
    
    if not query_text:
        await update.message.reply_text("❌ Укажи запрос. Пример: <code>/add наушники sony</code>", parse_mode="HTML")
        return
    
    query_id = add_query(user_id, query_text)
    await update.message.reply_text(
        f"✅ Запрос добавлен! ID: <b>{query_id}</b>\n"
        f"Текст: <code>{query_text}</code>\n"
        f"Результаты: 9:00 и 21:00 UTC",
        parse_mode="HTML"
    )


async def list_queries(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    queries = get_user_queries(user_id)
    
    if not queries:
        await update.message.reply_text("📭 Нет активных запросов.")
        return
    
    lines = ["📋 <b>Твои запросы:</b>\n"]
    for q in queries:
        lines.append(f"<b>{q['id']}</b>. {q['query_text']}")
    
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if not context.args:
        await update.message.reply_text("❌ Укажи ID. Пример: <code>/delete 3</code>", parse_mode="HTML")
        return
    
    try:
        query_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("❌ ID — число.")
        return
    
    if delete_query(query_id, user_id):
        await update.message.reply_text(f"✅ Запрос #{query_id} удалён.")
    else:
        await update.message.reply_text("❌ Запрос не найден.")


async def check(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query_text = " ".join(context.args)
    
    if not query_text:
        await update.message.reply_text("❌ Укажи запрос. Пример: <code>/check наушники sony</code>", parse_mode="HTML")
        return
    
    await update.message.reply_text(f"🔍 Ищу: <b>{query_text}</b>...", parse_mode="HTML")
    
    wb_items = await parse_wb(query_text)
    ozon_items = parse_ozon(query_text)
    
    all_items = wb_items + ozon_items
    all_items.sort(key=lambda x: x["price"])
    
    message = format_results(query_text, all_items)
    await update.message.reply_text(message, parse_mode="HTML", disable_web_page_preview=True)


async def history(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "❌ Укажи ссылку на товар. Пример: <code>/history https://www.wildberries.ru/catalog/123/detail.aspx</code>",
            parse_mode="HTML",
        )
        return

    url = context.args[0]
    items = get_item_history(url)
    await update.message.reply_text(
        format_item_history(url, items), parse_mode="HTML", disable_web_page_preview=True
    )


async def scheduled_parse(context: ContextTypes.DEFAULT_TYPE):
    queries = get_all_queries()

    for q in queries:
        query_id = q["id"]
        user_id = q["user_id"]
        query_text = q["query_text"]

        wb_items = await parse_wb(query_text)
        ozon_items = parse_ozon(query_text)

        all_items = wb_items + ozon_items
        all_items.sort(key=lambda x: x["price"])

        save_price_history(query_id, all_items)

        changes = get_price_changes(query_id)
        changes_message = format_price_changes(query_text, changes)
        if changes_message:
            try:
                await context.bot.send_message(
                    chat_id=user_id,
                    text=changes_message,
                    parse_mode="HTML",
                    disable_web_page_preview=True,
                )
            except Exception as e:
                print(f"Failed to send changes to {user_id}: {e}")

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
