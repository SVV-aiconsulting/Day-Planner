from __future__ import annotations

from datetime import datetime, time

from sqlalchemy import and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Category, ReminderLog, ScheduleEvent, User

DEFAULT_CATEGORIES = [
    "Подъем",
    "Сон",
    "Душ / уход за собой",
    "Завтрак",
    "Обед",
    "Ужин",
    "Работа",
    "Учеба",
    "Дорога",
    "Спорт",
    "Домашние дела",
    "Отдых",
    "Саморазвитие",
    "Чтение",
    "Медитация",
    "Планирование дня",
    "Сброс дня",
    "Свое мероприятие",
]
UNSET = object()


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalar_one_or_none()

    async def create(self, telegram_id: int) -> User:
        user = User(
            telegram_id=telegram_id,
            timezone="Europe/Moscow",
            week_start_day=0,
            weekend_days=[5, 6],
            default_reminder_minutes=10,
            weekly_review_enabled=True,
            weekly_review_time=time(20, 0),
        )
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_or_create(self, telegram_id: int) -> User:
        user = await self.get_by_telegram_id(telegram_id)
        if user is not None:
            return user
        return await self.create(telegram_id)

    async def update_settings(
        self,
        user: User,
        *,
        timezone: str | None = None,
        week_start_day: int | None = None,
        weekend_days: list[int] | None = None,
        default_reminder_minutes: int | None | object = UNSET,
        weekly_review_enabled: bool | None = None,
        weekly_review_time: time | None = None,
    ) -> User:
        if timezone is not None:
            user.timezone = timezone
        if week_start_day is not None:
            user.week_start_day = week_start_day
        if weekend_days is not None:
            user.weekend_days = weekend_days
        if default_reminder_minutes is not UNSET:
            user.default_reminder_minutes = default_reminder_minutes  # type: ignore[assignment]
        if weekly_review_enabled is not None:
            user.weekly_review_enabled = weekly_review_enabled
        if weekly_review_time is not None:
            user.weekly_review_time = weekly_review_time
        await self.session.flush()
        return user


class CategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def ensure_default_categories(self) -> None:
        result = await self.session.execute(
            select(Category).where(Category.is_default.is_(True))
        )
        existing = {c.name for c in result.scalars().all()}
        for name in DEFAULT_CATEGORIES:
            if name not in existing:
                self.session.add(Category(name=name, is_default=True, user_id=None))
        await self.session.flush()

    async def list_for_user(self, user_id: int) -> list[Category]:
        result = await self.session.execute(
            select(Category).where((Category.is_default.is_(True)) | (Category.user_id == user_id))
        )
        return sorted(result.scalars().all(), key=lambda c: (not c.is_default, c.name.lower()))

    async def create_custom(self, user_id: int, name: str) -> Category:
        category = Category(user_id=user_id, name=name, is_default=False)
        self.session.add(category)
        await self.session.flush()
        return category

    async def get_by_id(self, category_id: int) -> Category | None:
        result = await self.session.execute(select(Category).where(Category.id == category_id))
        return result.scalar_one_or_none()

    async def rename_custom(self, category: Category, new_name: str) -> Category:
        category.name = new_name
        await self.session.flush()
        return category

    async def delete_custom_if_unused(self, category: Category) -> bool:
        if category.is_default:
            return False
        events = await self.session.execute(
            select(ScheduleEvent).where(
                and_(ScheduleEvent.category_id == category.id, ScheduleEvent.is_active.is_(True))
            )
        )
        if events.first() is not None:
            return False
        await self.session.delete(category)
        await self.session.flush()
        return True


class EventRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        *,
        user_id: int,
        title: str,
        start_time: time,
        end_time: time | None,
        weekdays: list[int],
        reminder_minutes: int | None,
        category_id: int | None = None,
    ) -> ScheduleEvent:
        event = ScheduleEvent(
            user_id=user_id,
            title=title,
            start_time=start_time,
            end_time=end_time,
            weekdays=weekdays,
            reminder_minutes=reminder_minutes,
            category_id=category_id,
            is_active=True,
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_for_user(self, user_id: int, *, only_active: bool = True) -> list[ScheduleEvent]:
        stmt = select(ScheduleEvent).where(ScheduleEvent.user_id == user_id)
        if only_active:
            stmt = stmt.where(ScheduleEvent.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_for_user_weekday(self, user_id: int, weekday: int) -> list[ScheduleEvent]:
        events = await self.list_for_user(user_id, only_active=True)
        return [event for event in events if weekday in event.weekdays]

    async def get_by_id(self, event_id: int) -> ScheduleEvent | None:
        result = await self.session.execute(select(ScheduleEvent).where(ScheduleEvent.id == event_id))
        return result.scalar_one_or_none()

    async def delete(self, event: ScheduleEvent) -> None:
        await self.session.delete(event)
        await self.session.flush()

    async def update(self, event: ScheduleEvent, **fields: object) -> ScheduleEvent:
        for key, value in fields.items():
            setattr(event, key, value)
        await self.session.flush()
        return event

    async def delete_all_for_user(self, user_id: int) -> None:
        await self.session.execute(delete(ScheduleEvent).where(ScheduleEvent.user_id == user_id))
        await self.session.flush()


class ReminderRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def exists(self, user_id: int, event_id: int, reminder_datetime: datetime) -> bool:
        result = await self.session.execute(
            select(ReminderLog).where(
                ReminderLog.user_id == user_id,
                ReminderLog.event_id == event_id,
                ReminderLog.reminder_datetime == reminder_datetime,
            )
        )
        return result.scalar_one_or_none() is not None

    async def create(
        self,
        *,
        user_id: int,
        event_id: int,
        reminder_datetime: datetime,
        status: str,
    ) -> ReminderLog:
        item = ReminderLog(
            user_id=user_id,
            event_id=event_id,
            reminder_datetime=reminder_datetime,
            sent_at=datetime.utcnow(),
            status=status,
        )
        self.session.add(item)
        await self.session.flush()
        return item
