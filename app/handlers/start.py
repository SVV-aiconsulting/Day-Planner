from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.db import SessionLocal
from app.database.repositories import CategoryRepository, UserRepository
from app.keyboards.event_keyboards import reminder_options_keyboard, weekday_toggle_keyboard
from app.keyboards.main_menu import get_main_menu
from app.services.category_service import CategoryService
from app.services.validation_service import ValidationService
from app.states.onboarding import OnboardingStates
from app.texts import (
    MAIN_MENU_HINT,
    ONBOARDING_DEFAULT_REMINDER,
    ONBOARDING_REMINDER_MINUTES,
    ONBOARDING_TIMEZONE,
    ONBOARDING_WEEK_START,
    ONBOARDING_WEEKEND,
    WELCOME_TEXT,
)

router = Router(name="start")


def week_start_keyboard() -> InlineKeyboardBuilder:
    kb = InlineKeyboardBuilder()
    kb.button(text="Понедельник", callback_data="onb_week_start:0")
    kb.button(text="Воскресенье", callback_data="onb_week_start:6")
    kb.button(text="Другой день", callback_data="onb_week_start:custom")
    kb.adjust(2, 1)
    return kb


@router.message(CommandStart())
async def command_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        await user_repo.get_or_create(message.from_user.id)
        category_service = CategoryService(CategoryRepository(session))
        await category_service.bootstrap()
        await session.commit()

    await message.answer(WELCOME_TEXT)
    await message.answer(ONBOARDING_WEEK_START, reply_markup=week_start_keyboard().as_markup())
    await state.set_state(OnboardingStates.week_start)


@router.callback_query(OnboardingStates.week_start, F.data.startswith("onb_week_start:"))
async def onboarding_week_start(callback: CallbackQuery, state: FSMContext) -> None:
    choice = callback.data.split(":")[1]
    if choice == "custom":
        kb = InlineKeyboardBuilder()
        for day in range(7):
            kb.button(text=str(day + 1), callback_data=f"onb_week_start_custom:{day}")
        kb.adjust(4, 3)
        await callback.message.edit_text(
            "Выберите первый день недели (1=Пн ... 7=Вс).",
            reply_markup=kb.as_markup(),
        )
        await callback.answer()
        return

    await state.update_data(week_start_day=int(choice))
    await callback.message.edit_text(
        ONBOARDING_WEEKEND,
        reply_markup=weekday_toggle_keyboard(selected_days={5, 6}, prefix="onb_weekend"),
    )
    await state.update_data(weekend_days=[5, 6])
    await state.set_state(OnboardingStates.weekend_days)
    await callback.answer()


@router.callback_query(F.data.startswith("onb_week_start_custom:"))
async def onboarding_week_start_custom(callback: CallbackQuery, state: FSMContext) -> None:
    day = int(callback.data.split(":")[1])
    await state.update_data(week_start_day=day)
    await callback.message.edit_text(
        ONBOARDING_WEEKEND,
        reply_markup=weekday_toggle_keyboard(selected_days={5, 6}, prefix="onb_weekend"),
    )
    await state.update_data(weekend_days=[5, 6])
    await state.set_state(OnboardingStates.weekend_days)
    await callback.answer()


@router.callback_query(OnboardingStates.weekend_days, F.data.startswith("onb_weekend:"))
async def onboarding_weekend_days(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("weekend_days", [5, 6]))
    if token == "done":
        if not selected:
            await callback.answer("Выберите хотя бы один день", show_alert=True)
            return
        await state.update_data(weekend_days=sorted(selected))
        await callback.message.edit_text(ONBOARDING_TIMEZONE)
        await state.set_state(OnboardingStates.timezone)
        await callback.answer()
        return
    day = int(token)
    if day in selected:
        selected.remove(day)
    else:
        selected.add(day)
    await state.update_data(weekend_days=sorted(selected))
    await callback.message.edit_reply_markup(
        reply_markup=weekday_toggle_keyboard(selected_days=selected, prefix="onb_weekend")
    )
    await callback.answer()


@router.message(OnboardingStates.timezone)
async def onboarding_timezone(message: Message, state: FSMContext) -> None:
    try:
        timezone = ValidationService.validate_timezone(message.text.strip())
    except ValueError:
        await message.answer("Часовой пояс не распознан. Пример: Europe/Moscow")
        return
    await state.update_data(timezone=timezone)

    kb = InlineKeyboardBuilder()
    kb.button(text="Да", callback_data="onb_default_reminder:yes")
    kb.button(text="Нет", callback_data="onb_default_reminder:no")
    kb.adjust(2)
    await message.answer(ONBOARDING_DEFAULT_REMINDER, reply_markup=kb.as_markup())
    await state.set_state(OnboardingStates.default_reminder_enabled)


@router.callback_query(
    OnboardingStates.default_reminder_enabled, F.data.startswith("onb_default_reminder:")
)
async def onboarding_default_reminder(callback: CallbackQuery, state: FSMContext) -> None:
    enabled = callback.data.endswith("yes")
    if not enabled:
        await state.update_data(default_reminder_minutes=None)
        await finalize_onboarding(callback.message, state)
        await callback.answer()
        return
    await callback.message.edit_text(
        ONBOARDING_REMINDER_MINUTES,
        reply_markup=reminder_options_keyboard(prefix="onb_reminder"),
    )
    await state.set_state(OnboardingStates.reminder_minutes)
    await callback.answer()


@router.callback_query(OnboardingStates.reminder_minutes, F.data.startswith("onb_reminder:"))
async def onboarding_reminder_minutes(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    reminder = None if token == "none" else int(token)
    await state.update_data(default_reminder_minutes=reminder)
    await finalize_onboarding(callback.message, state)
    await callback.answer()


async def finalize_onboarding(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_or_create(message.from_user.id)
        await user_repo.update_settings(
            user,
            timezone=data["timezone"],
            week_start_day=data["week_start_day"],
            weekend_days=data["weekend_days"],
            default_reminder_minutes=data.get("default_reminder_minutes"),
        )
        await session.commit()

    await state.clear()
    await message.answer(
        "Настройка завершена. Давайте создадим первое мероприятие командой /add или кнопкой ➕ Добавить.",
        reply_markup=get_main_menu(),
    )
    await message.answer(MAIN_MENU_HINT)
