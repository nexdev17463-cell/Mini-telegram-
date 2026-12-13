# bot/main.py
import asyncio
from pyrogram import Client, idle
from .handlers import register
from .config import API_ID, API_HASH, BOT_TOKEN


async def main():
    app = Client(
        "qr_login_bot",
        api_id=API_ID,
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
    )
    register(app)
    await app.start()
    print("Bot running. Trigger /open from Telegram.")
    await idle()
    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
