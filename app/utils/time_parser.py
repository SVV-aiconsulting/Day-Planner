from __future__ import annotations

import re
from datetime import time

TIME_RE = re.compile(r"^\s*(\d{1,2})[:.](\d{2})\s*$")
RANGE_RE = re.compile(
    r"^\s*(\d{1,2}[:.]\d{2})\s*(?:-|–|до)\s*(\d{1,2}[:.]\d{2})\s*$",
    re.IGNORECASE,
)


def _parse_single(value: str) -> time:
    match = TIME_RE.match(value)
    if not match:
        raise ValueError("Некорректный формат времени")
    hours = int(match.group(1))
    minutes = int(match.group(2))
    if not (0 <= hours <= 23 and 0 <= minutes <= 59):
        raise ValueError("Время должно быть в диапазоне 00:00-23:59")
    return time(hours, minutes)


def parse_time_or_interval(value: str) -> tuple[time, time | None]:
    stripped = value.strip()
    range_match = RANGE_RE.match(stripped)
    if range_match:
        start = _parse_single(range_match.group(1))
        end = _parse_single(range_match.group(2))
        if (end.hour, end.minute) <= (start.hour, start.minute):
            raise ValueError("Конец интервала должен быть позже начала")
        return start, end
    single = _parse_single(stripped)
    return single, None

