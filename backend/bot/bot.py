"""Точка входа Telegram-бота (aiogram 3). Запуск: python -m backend.bot.bot"""
from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from dotenv import load_dotenv

# .env лежит в корне work-dashboard/
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from .handlers import router          # noqa: E402  (после load_dotenv)
from .scheduler import setup_scheduler  # noqa: E402


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    token = os.getenv("BOT_TOKEN")
    if not token:
        raise SystemExit("BOT_TOKEN не задан в .env")

    bot = Bot(token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()
    dp.include_router(router)
    setup_scheduler(bot)

    logging.info("bot polling started")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
