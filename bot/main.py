"""Entry point for the Telegram music transit bot."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode

from .config import load_config
from .handlers import build_router
from .transit import TransitManager

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    config = load_config()
    bot = Bot(token=config.telegram_token, parse_mode=ParseMode.HTML)
    manager = TransitManager(config.services)
    dispatcher = Dispatcher()
    available_services = list(config.services.keys())
    dispatcher.include_router(build_router(manager, available_services))

    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
