from __future__ import annotations

import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.database.models import User
from app.keyboards.schedule_keyboards import weekly_review_keyboard
from app.services.schedule_service import ScheduleService

logger = logging.getLogger(__name__)


class WeeklyReviewService:
    def __init__(self, session_maker: async_sessionmaker, bot: Bot) -> None:
        self.session_maker = session_maker
        self.bot = bot

    async def tick(self) -> None:
        async with self.session_maker() as session:
            users = (await session.execute(select(User))).scalars().all()
            for user in users:
                if not user.weekly_review_enabled:
                    continue
                now_local = datetime.now(tz=ZoneInfo(user.timezone))
                if ScheduleService.is_weekly_review_due(user, now_local):
                    try:
                        await self.bot.send_message(
                            user.telegram_id,
                            "Неделя завершилась. Что делаем с расписанием на следующую неделю?",
                            reply_markup=weekly_review_keyboard(),
                        )
                    except Exception:  # noqa: BLE001
                        logger.exception(
                            "Failed to send weekly review message to user_id=%s", user.id
                        )
