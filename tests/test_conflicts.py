from datetime import time

from app.services.schedule_service import ScheduleService


def test_events_conflict_detected() -> None:
    assert ScheduleService.events_conflict(time(11, 0), time(13, 0), time(9, 30), time(12, 0))


def test_events_conflict_not_detected() -> None:
    assert not ScheduleService.events_conflict(
        time(12, 0), time(13, 0), time(9, 30), time(12, 0)
    )

