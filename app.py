import os
import asyncio
from flask import Flask, request
from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes
from pyquotex.stable_api import Quotex

# Render-এর Environment Variables থেকে পড়ুন
TOKEN = os.environ.get("TELEGRAM_TOKEN")
QX_EMAIL = os.environ.get("QX_EMAIL")
QX_PASSWORD = os.environ.get("QX_PASSWORD")

app = Flask(__name__)
bot = Bot(token=TOKEN)
telegram_app = Application.builder().token(TOKEN).build()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Bot চালু আছে।\nকমান্ড: /trade EURUSD_otc call 1 60")

async def trade(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if len(args) != 4:
        await update.message.reply_text("ব্যবহার: /trade অ্যাসেট দিক পরিমাণ সেকেন্ড")
        return
    
    asset, direction, amount, duration = args[0], args[1], float(args[2]), int(args[3])
    await update.message.reply_text(f"অর্ডার প্রক্রিয়াকরণ চলছে: {asset} {direction} {amount}$ {duration}s ...")
    
    try:
        # Quotex ক্লায়েন্ট শুরু করুন
        client = Quotex(email=QX_EMAIL, password=QX_PASSWORD, lang="en")
        check, msg = await client.connect()
        if not check:
            await update.message.reply_text(f"Quotex সংযোগ ব্যর্থ: {msg}")
            return
        
        # ডেমো অ্যাকাউন্টে সুইচ করুন
        await client.change_account("PRACTICE")
        
        # উপলব্ধ কিনা যাচাই করুন
        asset_name, asset_data = await client.get_available_asset(asset, force_open=True)
        if not asset_data[2]:
            await update.message.reply_text(f"{asset} বর্তমানে উপলব্ধ নেই বা বাজার বন্ধ")
            await client.close()
            return
            
        # অর্ডার দিন
        status, buy_info = await client.buy(amount, asset_name, direction, duration)
        await client.close()
        
        if status:
            await update.message.reply_text(f"অর্ডার সফল! ID: {buy_info['id']}")
        else:
            await update.message.reply_text(f"অর্ডার ব্যর্থ: {buy_info}")
            
    except Exception as e:
        await update.message.reply_text(f"ত্রুটি: {str(e)}")

telegram_app.add_handler(CommandHandler("start", start))
telegram_app.add_handler(CommandHandler("trade", trade))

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
    return "OK", 200

if __name__ == "__main__":
    # Render স্বয়ংক্রিয়ভাবে PORT এনভায়রনমেন্ট ভেরিয়েবল প্রদান করে
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
