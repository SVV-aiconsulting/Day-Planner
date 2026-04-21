from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from app.database.models import ScheduleEvent, User
from app.database.repositories import EventRepository
from app.utils.formatters import format_day_schedule


@dataclass
class ConflictResult:
    has_conflict: bool
    conflicts: list[ScheduleEvent]


class ScheduleService:
    def __init__(self, event_repo: EventRepository) -> None:
        self.event_repo = event_repo

    @staticmethod
    def events_conflict(
        candidate_start: time,
        candidate_end: time | None,
        existing_start: time,
        existing_end: time | None,
    ) -> bool:
        c_end = candidate_end or candidate_start
        e_end = existing_end or existing_start
        return (candidate_start < e_end) and (existing_start < c_end)

    async def check_conflicts(
        self,
        *,
        user_id: int,
        weekdays: list[int],
        start_time: time,
        end_time: time | None,
        exclude_event_id: int | None = None,
    ) -> ConflictResult:
        events = await self.event_repo.list_for_user(user_id, only_active=True)
        conflicts: list[ScheduleEvent] = []
        for item in events:
            if exclude_event_id is not None and item.id == exclude_event_id:
                continue
            if not set(weekdays).intersection(item.weekdays):
                continue
            if self.events_conflict(start_time, end_time, item.start_time, item.end_time):
                conflicts.append(item)
        return ConflictResult(has_conflict=bool(conflicts), conflicts=conflicts)

    async def get_events_for_date(self, user_id: int, target_date: date) -> list[ScheduleEvent]:
        weekday = target_date.weekday()
        return await self.event_repo.list_for_user_weekday(user_id, weekday)

    async def render_day(self, user_id: int, target_date: date) -> str:
        events = await self.get_events_for_date(user_id, target_date)
        return format_day_schedule(target_date, target_date.weekday(), events)

    async def render_week(self, user: User, pivot_date: date | None = None) -> str:
        if pivot_date is None:
            pivot_date = date.today()
        delta = (pivot_date.weekday() - user.week_start_day) % 7
        week_start = pivot_date - timedelta(days=delta)
        blocks: list[str] = []
        for offset in range(7):
            current = week_start + timedelta(days=offset)
            blocks.append(await self.render_day(user.id, current))
        return "\n\n".join(blocks)

    @staticmethod
    def is_weekly_review_due(user: User, now_local: datetime) -> bool:
        # День завершения недели зависит от выбранного старта недели.
        review_weekday = (user.week_start_day - 1) % 7
        return (
            now_local.weekday() == review_weekday
            and now_local.hour == user.weekly_review_time.hour
            and now_local.minute == user.weekly_review_time.minute
        )
