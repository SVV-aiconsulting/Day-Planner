from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.models import Category, ScheduleEvent
from app.utils.weekday_parser import WEEKDAY_NAMES


REMINDER_OPTIONS: list[tuple[str, str]] = [
    ("В момент начала", "0"),
    ("За 5 минут", "5"),
    ("За 10 минут", "10"),
    ("За 15 минут", "15"),
    ("За 30 минут", "30"),
    ("Без напоминаний", "none"),
]


def categories_keyboard(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for category in categories:
        builder.button(
            text=f"{'⭐ ' if category.is_default else ''}{category.name}",
            callback_data=f"add_category:{category.id}",
        )
    builder.button(text="✍️ Ввести свое название", callback_data="add_category:custom")
    builder.adjust(2)
    return builder.as_markup()


def reminder_options_keyboard(prefix: str = "add_reminder") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for label, value in REMINDER_OPTIONS:
        builder.button(text=label, callback_data=f"{prefix}:{value}")
    builder.adjust(2, 2, 2)
    return builder.as_markup()


def repeat_options_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Один день", callback_data="add_repeat:single"),
                InlineKeyboardButton(text="Несколько дней", callback_data="add_repeat:multi"),
            ],
            [
                InlineKeyboardButton(text="Каждый день", callback_data="add_repeat:everyday"),
                InlineKeyboardButton(text="Будни", callback_data="add_repeat:weekdays"),
            ],
            [
                InlineKeyboardButton(text="Выходные", callback_data="add_repeat:weekend"),
                InlineKeyboardButton(text="Свой набор", callback_data="add_repeat:custom"),
            ],
        ]
    )


def weekday_toggle_keyboard(selected_days: set[int], prefix: str = "add_day") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for day in range(7):
        marker = "✅ " if day in selected_days else ""
        builder.button(text=f"{marker}{WEEKDAY_NAMES[day]}", callback_data=f"{prefix}:{day}")
    builder.button(text="Готово", callback_data=f"{prefix}:done")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def add_confirm_keyboard(has_conflict: bool) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    if has_conflict:
        rows.append([InlineKeyboardButton(text="Изменить время", callback_data="add_confirm:edit_time")])
        rows.append(
            [
                InlineKeyboardButton(
                    text="Добавить несмотря на конфликт",
                    callback_data="add_confirm:force_save",
                )
            ]
        )
    else:
        rows.append([InlineKeyboardButton(text="✅ Подтвердить", callback_data="add_confirm:save")])
    rows.append([InlineKeyboardButton(text="❌ Отмена", callback_data="add_confirm:cancel")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def events_pick_keyboard(events: list[ScheduleEvent], prefix: str = "edit_pick_event") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for event in events:
        start = event.start_time.strftime("%H:%M")
        end = f"-{event.end_time.strftime('%H:%M')}" if event.end_time else ""
        builder.button(text=f"{start}{end} {event.title}", callback_data=f"{prefix}:{event.id}")
    builder.adjust(1)
    return builder.as_markup()


def edit_event_actions_keyboard(event_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Изменить название",
                    callback_data=f"edit_action:title:{event_id}",
                ),
                InlineKeyboardButton(
                    text="Изменить время",
                    callback_data=f"edit_action:time:{event_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Изменить дни",
                    callback_data=f"edit_action:days:{event_id}",
                ),
                InlineKeyboardButton(
                    text="Изменить напоминание",
                    callback_data=f"edit_action:reminder:{event_id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text="Отключить/включить",
                    callback_data=f"edit_action:toggle:{event_id}",
                ),
                InlineKeyboardButton(
                    text="Копировать на дни",
                    callback_data=f"edit_action:copy:{event_id}",
                ),
            ],
            [InlineKeyboardButton(text="Удалить", callback_data=f"edit_action:delete:{event_id}")],
            [InlineKeyboardButton(text="Назад", callback_data="edit_action:back")],
        ]
    )

