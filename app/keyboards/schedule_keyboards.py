from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.utils.weekday_parser import WEEKDAY_NAMES


def schedule_menu_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Сегодня", callback_data="schedule:today")
    builder.button(text="Завтра", callback_data="schedule:tomorrow")
    builder.button(text="Выбрать день", callback_data="schedule:pick_day")
    builder.button(text="Вся неделя", callback_data="schedule:week")
    builder.button(text="Добавить мероприятие", callback_data="schedule:add")
    builder.button(text="Редактировать мероприятие", callback_data="schedule:edit")
    builder.adjust(2, 2, 1, 1)
    return builder.as_markup()


def weekday_pick_keyboard(prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for day in range(7):
        builder.button(text=WEEKDAY_NAMES[day], callback_data=f"{prefix}:{day}")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()


def weekly_review_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Оставить прежнее",
                    callback_data="weekly_review:keep",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Скорректировать расписание",
                    callback_data="weekly_review:edit",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Посмотреть текущую неделю",
                    callback_data="weekly_review:view_week",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отключить еженедельный вопрос",
                    callback_data="weekly_review:disable",
                )
            ],
        ]
    )

