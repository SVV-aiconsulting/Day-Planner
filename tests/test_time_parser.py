from datetime import time

import pytest

from app.utils.time_parser import parse_time_or_interval


@pytest.mark.parametrize(
    ("raw", "expected_start", "expected_end"),
    [
        ("7:00", time(7, 0), None),
        ("07:00", time(7, 0), None),
        ("7.00", time(7, 0), None),
        ("07.00", time(7, 0), None),
        ("7:00-7:30", time(7, 0), time(7, 30)),
        ("07:00 – 07:30", time(7, 0), time(7, 30)),
        ("07:00 до 07:30", time(7, 0), time(7, 30)),
    ],
)
def test_parse_time_or_interval_valid(raw: str, expected_start: time, expected_end: time | None) -> None:
    start, end = parse_time_or_interval(raw)
    assert start == expected_start
    assert end == expected_end


@pytest.mark.parametrize("raw", ["25:00", "23:80", "10:00-09:00", "abc"])
def test_parse_time_or_interval_invalid(raw: str) -> None:
    with pytest.raises(ValueError):
        parse_time_or_interval(raw)

