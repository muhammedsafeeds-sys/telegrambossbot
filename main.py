import os
import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load env
load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# Timezone
IST = ZoneInfo("Asia/Kolkata")

# In-memory task storage
tasks = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👔 I'm your BossBot. Use /addtask <task> | <HH:MM> to schedule an order.")

async def addtask(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        text = " ".join(context.args)
        task, time_str = text.split("|")
        task = task.strip()
        time_str = time_str.strip()

        # Parse time
        now = datetime.now(IST)
        hour, minute = map(int, time_str.split(":"))
        task_time = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if task_time < now:
            task_time += timedelta(days=1)

        # Schedule job
        job = context.job_queue.run_once(remind_task, when=task_time - now, chat_id=update.effective_chat.id, data=task)

        # Save task
        tasks[job] = (task, task_time)
        await update.message.reply_text(f"✅ Task scheduled: {task} at {task_time.strftime('%H:%M')} IST")
    except Exception as e:
        await update.message.reply_text("❌ Usage: /addtask <task> | <HH:MM>")
        logger.error(e)

async def remind_task(context: ContextTypes.DEFAULT_TYPE):
    job = context.job
    task = job.data
    await context.bot.send_message(job.chat_id, text=f"⏰ Order: {task}. Report with /done {task} when finished.")

async def done(update: Update, context: ContextTypes.DEFAULT_TYPE):
    task = " ".join(context.args)
    if task:
        await update.message.reply_text(f"👍 Good job completing: {task}")
    else:
        await update.message.reply_text("✅ Task marked done!")

if __name__ == "__main__":
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("addtask", addtask))
    app.add_handler(CommandHandler("done", done))

    app.run_polling()
