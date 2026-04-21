from datetime import date, time
from types import SimpleNamespace

from app.utils.formatters import event_sort_key, format_day_schedule


def _event(title: str, start_h: int, start_m: int, end_h: int | None = None, end_m: int = 0):
    return SimpleNamespace(
        title=title,
        start_time=time(start_h, start_m),
        end_time=time(end_h, end_m) if end_h is not None else None,
    )


def test_event_sorting_by_time() -> None:
    events = [_event("B", 9, 0), _event("A", 7, 0), _event("C", 8, 30)]
    sorted_titles = [e.title for e in sorted(events, key=event_sort_key)]
    assert sorted_titles == ["A", "C", "B"]


def test_format_day_schedule_empty() -> None:
    output = format_day_schedule(date(2026, 4, 20), 0, [])
    assert "На этот день пока ничего не запланировано." in output


def test_format_day_schedule_has_items() -> None:
    output = format_day_schedule(
        date(2026, 4, 20),
        0,
        [_event("Подъем", 7, 0), _event("Завтрак", 7, 30, 8, 0)],
    )
    assert "07:00 — Подъем" in output
    assert "07:30-08:00 — Завтрак" in output

