from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.exceptions import TelegramNetworkError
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

    proxy_url = settings.telegram_proxy_url
    # В aiogram AiohttpSession параметр `timeout` — это float (секунды), а не aiohttp.ClientTimeout.
    # Proxy (HTTP/SOCKS) реализуется через пакет aiohttp-socks.
    session = AiohttpSession(proxy=proxy_url, timeout=float(settings.telegram_timeout_sec))

    bot = Bot(token=settings.bot_token, session=session)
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

    backoff_sec = 2
    attempts_left = 5
    try:
        while True:
            try:
                await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
                break
            except TelegramNetworkError as exc:
                attempts_left -= 1
                logging.error(
                    "Не удается подключиться к api.telegram.org (TelegramNetworkError). "
                    "Проверьте интернет/фаервол/прокси. Ошибка: %s",
                    exc,
                )
                if attempts_left <= 0:
                    raise
                logging.info("Повтор через %s сек... (осталось попыток: %s)", backoff_sec, attempts_left)
                await asyncio.sleep(backoff_sec)
                backoff_sec = min(backoff_sec * 2, 60)
    finally:
        await bot.session.close()
        await engine.dispose()
        await asyncio.sleep(0)
