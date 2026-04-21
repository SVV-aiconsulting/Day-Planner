from __future__ import annotations

WEEKDAY_ALIASES = {
    "понедельник": 0,
    "пн": 0,
    "вторник": 1,
    "вт": 1,
    "среда": 2,
    "ср": 2,
    "четверг": 3,
    "чт": 3,
    "пятница": 4,
    "пт": 4,
    "суббота": 5,
    "сб": 5,
    "воскресенье": 6,
    "вс": 6,
}

WEEKDAY_NAMES = {
    0: "Понедельник",
    1: "Вторник",
    2: "Среда",
    3: "Четверг",
    4: "Пятница",
    5: "Суббота",
    6: "Воскресенье",
}


def parse_weekdays(text: str) -> list[int]:
    raw = text.lower().replace(",", " ").split()
    if not raw:
        raise ValueError("Не указаны дни недели")
    days: set[int] = set()
    for token in raw:
        if token not in WEEKDAY_ALIASES:
            raise ValueError(f"Не распознан день недели: {token}")
        days.add(WEEKDAY_ALIASES[token])
    return sorted(days)


def format_weekdays(days: list[int]) -> str:
    if not days:
        return "Нет дней"
    return ", ".join(WEEKDAY_NAMES[d] for d in sorted(set(days)))

