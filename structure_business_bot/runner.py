from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from structure_business_bot.config import load_settings
from structure_business_bot.db import create_engine, create_sessionmaker
from structure_business_bot.handlers import admin, cleaner, common, manager, orders
from structure_business_bot.middlewares import DbSessionMiddleware, SettingsMiddleware


async def run_bot() -> None:
    settings = load_settings()

    Path(Path(settings.log_file).parent).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.FileHandler(settings.log_file, encoding="utf-8"), logging.StreamHandler()],
    )

    bot = Bot(token=settings.bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    engine = create_engine(settings)
    sessionmaker = create_sessionmaker(engine)

    dp.message.middleware(SettingsMiddleware(settings))
    dp.callback_query.middleware(SettingsMiddleware(settings))
    dp.message.middleware(DbSessionMiddleware(sessionmaker))
    dp.callback_query.middleware(DbSessionMiddleware(sessionmaker))

    dp.include_router(common.router)
    dp.include_router(admin.router)
    dp.include_router(manager.router)
    dp.include_router(cleaner.router)
    dp.include_router(orders.router)

    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()
        await engine.dispose()
        await asyncio.sleep(0)  # allow graceful close

