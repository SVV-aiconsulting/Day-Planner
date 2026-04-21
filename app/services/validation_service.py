from __future__ import annotations

from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class ValidationService:
    @staticmethod
    def validate_timezone(value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError("Неизвестный часовой пояс") from exc
        return value

    @staticmethod
    def validate_weekdays(days: list[int]) -> list[int]:
        if not days:
            raise ValueError("Нужно выбрать хотя бы один день")
        invalid = [d for d in days if d < 0 or d > 6]
        if invalid:
            raise ValueError("Некорректные дни недели")
        return sorted(set(days))

    @staticmethod
    def validate_reminder_minutes(value: int | None) -> int | None:
        allowed = {None, 0, 5, 10, 15, 30}
        if value not in allowed:
            raise ValueError("Допустимы: 0, 5, 10, 15, 30 или без напоминаний")
        return value

