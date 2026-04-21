from __future__ import annotations

import asyncio
import logging

from app.bot import BotApp
from app.config import get_settings


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


async def run() -> None:
    configure_logging()
    app = BotApp()
    await app.startup()
    try:
        await app.dp.start_polling(app.bot, allowed_updates=app.dp.resolve_used_update_types())
    finally:
        await app.shutdown()


if __name__ == "__main__":
    asyncio.run(run())

