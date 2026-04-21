from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.database.db import SessionLocal, close_db, init_db
from app.handlers import get_routers
from app.services.reminder_service import ReminderService
from app.services.weekly_review_service import WeeklyReviewService

logger = logging.getLogger(__name__)


class BotApp:
    def __init__(self) -> None:
        settings = get_settings()
        session = (
            AiohttpSession(proxy=settings.telegram_proxy_url)
            if settings.telegram_proxy_url
            else AiohttpSession()
        )
        self.bot = Bot(
            token=settings.bot_token,
            default=DefaultBotProperties(parse_mode="HTML"),
            session=session,
        )
        self.dp = Dispatcher()
        self.scheduler = AsyncIOScheduler()
        self.reminder_service = ReminderService(SessionLocal, self.bot)
        self.weekly_review_service = WeeklyReviewService(SessionLocal, self.bot)
        self._tick_seconds = settings.reminder_tick_seconds

    async def startup(self) -> None:
        await init_db()
        for router in get_routers():
            self.dp.include_router(router)
        self.scheduler.add_job(self.reminder_service.tick, "interval", seconds=self._tick_seconds)
        self.scheduler.add_job(self.weekly_review_service.tick, "interval", seconds=60)
        self.scheduler.start()
        logger.info("Scheduler started")

    async def shutdown(self) -> None:
        try:
            self.scheduler.shutdown(wait=False)
        except Exception:  # noqa: BLE001
            logger.exception("Scheduler shutdown error")
        await self.bot.session.close()
        await close_db()
        logger.info("Bot shutdown complete")
