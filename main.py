import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import BOT_TOKEN
from database import init_db
from handlers import (
    start, registration, menu, profile, rating,
    who_rated_me, messages, complaints, admin
)

async def main():
    logging.basicConfig(level=logging.INFO)
    await init_db()

    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()

    dp.include_router(start.router)
    dp.include_router(registration.router)
    dp.include_router(menu.router)
    dp.include_router(profile.router)
    dp.include_router(rating.router)
    dp.include_router(who_rated_me.router)
    dp.include_router(messages.router)
    dp.include_router(complaints.router)
    dp.include_router(admin.router)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())