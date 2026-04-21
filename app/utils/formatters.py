from __future__ import annotations

from datetime import date

from app.database.models import ScheduleEvent
from app.texts import EMPTY_DAY_TEXT
from app.utils.weekday_parser import WEEKDAY_NAMES


def event_sort_key(event: ScheduleEvent) -> tuple[int, int, int, int]:
    end = event.end_time or event.start_time
    return (
        event.start_time.hour,
        event.start_time.minute,
        end.hour,
        end.minute,
    )


def format_event_time(event: ScheduleEvent) -> str:
    start = event.start_time.strftime("%H:%M")
    if event.end_time is None:
        return start
    return f"{start}-{event.end_time.strftime('%H:%M')}"


def format_day_schedule(day: date, weekday: int, events: list[ScheduleEvent]) -> str:
    header = f"{WEEKDAY_NAMES[weekday]} ({day.strftime('%d.%m.%Y')})"
    if not events:
        return f"{header}\n\n{EMPTY_DAY_TEXT}"
    lines = [header, ""]
    for event in sorted(events, key=event_sort_key):
        lines.append(f"{format_event_time(event)} — {event.title}")
    return "\n".join(lines)

