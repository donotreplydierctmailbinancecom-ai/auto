import os
import asyncio
from flask import Flask, request
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes
from pyquotex.stable_api import Quotex
from pyquotex.utils.account_type import AccountType

# Render Environment Variables থেকে কনফিগারেশন পড়ুন
TOKEN = os.environ.get("TELEGRAM_TOKEN")
QX_EMAIL = os.environ.get("QX_EMAIL")
QX_PASSWORD = os.environ.get("QX_PASSWORD")
PORT = int(os.environ.get("PORT", 10000))

app = Flask(__name__)
bot = Bot(token=TOKEN)
telegram_app = Application.builder().token(TOKEN).build()

async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Quotex Demo Bot চালু আছে।\nকমান্ড: /trade EURUSD_otc call 1 60")

async def trade_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) != 4:
        await update.message.reply_text("ব্যবহার: /trade অ্যাসেট দিক পরিমাণ সেকেন্ড\nযেমন: /trade EURUSD_otc call 1 60")
        return
    asset, direction, amount_str, duration_str = args
    try:
        amount = float(amount_str)
        duration = int(duration_str)
    except ValueError:
        await update.message.reply_text("সংখ্যার ফরম্যাট ভুল")
        return

    await update.message.reply_text(f"অর্ডার দেওয়া হচ্ছে: {asset} {direction} {amount}$ {duration}s ...")
    try:
        client = Quotex(email=QX_EMAIL, password=QX_PASSWORD, lang="en")
        check, msg = await client.connect()
        if not check:
            await update.message.reply_text(f"Quotex সংযোগ ব্যর্থ: {msg}")
            return
        await client.change_account(AccountType.DEMO)
        result = await client.buy(amount, asset, direction, duration)
        await client.close()
        await update.message.reply_text(f"ফলাফল: {result}")
    except Exception as e:
        await update.message.reply_text(f"ত্রুটি: {str(e)}")

telegram_app.add_handler(CommandHandler("start", start_cmd))
telegram_app.add_handler(CommandHandler("trade", trade_cmd))

@app.route(f"/{TOKEN}", methods=["POST"])
def webhook():
    try:
        update = Update.de_json(request.get_json(force=True), bot)
        asyncio.run(telegram_app.process_update(update))
    except Exception as e:
        print(f"Webhook ত্রুটি: {e}")
    return "OK", 200

@app.route("/health")
def health():
    # UptimeRobot এই এন্ডপয়েন্ট ব্যবহার করে অ্যাপ জাগিয়ে রাখবে
    return "OK", 200

@app.route("/")
def index():
    return "Bot is running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
