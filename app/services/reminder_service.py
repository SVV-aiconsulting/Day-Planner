from __future__ import annotations

import logging
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.database.models import User
from app.database.repositories import EventRepository, ReminderRepository
from app.utils.formatters import format_event_time

logger = logging.getLogger(__name__)


class ReminderService:
    def __init__(self, session_maker: async_sessionmaker, bot: Bot) -> None:
        self.session_maker = session_maker
        self.bot = bot

    async def tick(self) -> None:
        async with self.session_maker() as session:
            users = (await session.execute(select(User))).scalars().all()
            for user in users:
                await self._process_user(session_maker=self.session_maker, user=user)

    async def _process_user(self, *, session_maker: async_sessionmaker, user: User) -> None:
        async with session_maker() as session:
            event_repo = EventRepository(session)
            reminder_repo = ReminderRepository(session)
            now_local = datetime.now(tz=ZoneInfo(user.timezone))
            weekday = now_local.weekday()
            events = await event_repo.list_for_user_weekday(user.id, weekday)

            for event in events:
                reminder_minutes = (
                    event.reminder_minutes
                    if event.reminder_minutes is not None
                    else user.default_reminder_minutes
                )
                if reminder_minutes is None:
                    continue
                event_start_local = now_local.replace(
                    hour=event.start_time.hour,
                    minute=event.start_time.minute,
                    second=0,
                    microsecond=0,
                )
                reminder_local = event_start_local - timedelta(minutes=reminder_minutes)
                diff_seconds = abs((now_local - reminder_local).total_seconds())
                if diff_seconds > 59:
                    continue

                reminder_utc = reminder_local.astimezone(ZoneInfo("UTC"))
                if await reminder_repo.exists(user.id, event.id, reminder_utc):
                    continue

                message = (
                    f"Сейчас по расписанию: {event.title}, {format_event_time(event)}"
                    if reminder_minutes == 0
                    else f"Через {reminder_minutes} минут: {event.title}, {format_event_time(event)}"
                )
                try:
                    await self.bot.send_message(chat_id=user.telegram_id, text=message)
                    await reminder_repo.create(
                        user_id=user.id,
                        event_id=event.id,
                        reminder_datetime=reminder_utc,
                        status="sent",
                    )
                except Exception:  # noqa: BLE001
                    logger.exception("Failed to send reminder for event_id=%s", event.id)
                    await reminder_repo.create(
                        user_id=user.id,
                        event_id=event.id,
                        reminder_datetime=reminder_utc,
                        status="error",
                    )
            await session.commit()

