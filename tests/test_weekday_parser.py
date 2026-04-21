import pytest

from app.utils.weekday_parser import format_weekdays, parse_weekdays


def test_parse_weekdays_short_and_full() -> None:
    assert parse_weekdays("пн ср пятница") == [0, 2, 4]


def test_format_weekdays() -> None:
    assert format_weekdays([0, 2, 4]) == "Понедельник, Среда, Пятница"


def test_parse_weekdays_invalid() -> None:
    with pytest.raises(ValueError):
        parse_weekdays("пн foo")

