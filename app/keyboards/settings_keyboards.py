from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.models import Category


def settings_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Первый день недели", callback_data="settings:week_start")],
            [InlineKeyboardButton(text="Выходные дни", callback_data="settings:weekend_days")],
            [InlineKeyboardButton(text="Часовой пояс", callback_data="settings:timezone")],
            [
                InlineKeyboardButton(
                    text="Напоминания по умолчанию",
                    callback_data="settings:default_reminder",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Время еженедельной проверки",
                    callback_data="settings:weekly_time",
                )
            ],
            [
                InlineKeyboardButton(
                    text="Вкл/выкл еженедельный вопрос",
                    callback_data="settings:weekly_toggle",
                )
            ],
            [InlineKeyboardButton(text="Сбросить настройки", callback_data="settings:reset")],
            [InlineKeyboardButton(text="Мои категории", callback_data="settings:categories")],
            [
                InlineKeyboardButton(
                    text="Удалить все расписание",
                    callback_data="settings:delete_all",
                )
            ],
        ]
    )


def categories_manage_keyboard(categories: list[Category]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="➕ Создать категорию", callback_data="settings_category:create")
    for category in categories:
        builder.button(
            text=f"✏️ {category.name}",
            callback_data=f"settings_category:rename:{category.id}",
        )
        builder.button(
            text=f"🗑 {category.name}",
            callback_data=f"settings_category:delete:{category.id}",
        )
    builder.adjust(1, 2)
    return builder.as_markup()
