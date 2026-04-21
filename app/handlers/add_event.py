from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database.db import SessionLocal
from app.database.repositories import CategoryRepository, EventRepository, UserRepository
from app.keyboards.event_keyboards import (
    add_confirm_keyboard,
    categories_keyboard,
    reminder_options_keyboard,
    repeat_options_keyboard,
    weekday_toggle_keyboard,
)
from app.keyboards.main_menu import get_main_menu
from app.services.category_service import CategoryService
from app.services.schedule_service import ScheduleService
from app.utils.time_parser import parse_time_or_interval
from app.utils.weekday_parser import format_weekdays
from app.states.add_event import AddEventStates

router = Router(name="add_event")


async def _open_add_flow(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user is None:
            await message.answer("Сначала запустите /start")
            return
        categories = await CategoryService(CategoryRepository(session)).list_categories(user.id)
    await message.answer(
        "Шаг 1/6. Выберите категорию или введите свое название:",
        reply_markup=categories_keyboard(categories),
    )
    await state.update_data(telegram_id=message.from_user.id)
    await state.set_state(AddEventStates.choose_category)


@router.message(Command("add"))
@router.message(lambda message: message.text == "➕ Добавить")
async def add_start(message: Message, state: FSMContext) -> None:
    await _open_add_flow(message, state)


@router.callback_query(AddEventStates.choose_category, F.data.startswith("add_category:"))
async def choose_category(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    if token == "custom":
        await callback.message.answer("Введите название мероприятия:")
        await state.set_state(AddEventStates.custom_title)
        await callback.answer()
        return

    category_id = int(token)
    async with SessionLocal() as session:
        category = await CategoryRepository(session).get_by_id(category_id)
    if category is None:
        await callback.answer("Категория не найдена", show_alert=True)
        return
    await state.update_data(title=category.name, category_id=category.id)
    await callback.message.answer("Шаг 2/6. Введите время (например, 07:00 или 07:00-07:30):")
    await state.set_state(AddEventStates.time_range)
    await callback.answer()


@router.message(AddEventStates.custom_title)
async def custom_title_entered(message: Message, state: FSMContext) -> None:
    title = message.text.strip()
    if len(title) < 2:
        await message.answer("Название слишком короткое.")
        return
    await state.update_data(title=title, category_id=None)
    await message.answer("Шаг 2/6. Введите время (например, 07:00 или 07:00-07:30):")
    await state.set_state(AddEventStates.time_range)


@router.message(AddEventStates.time_range)
async def add_time(message: Message, state: FSMContext) -> None:
    try:
        start_time, end_time = parse_time_or_interval(message.text)
    except ValueError as exc:
        await message.answer(f"Ошибка: {exc}")
        return
    await state.update_data(start_time=start_time.isoformat(), end_time=end_time.isoformat() if end_time else None)
    await message.answer("Шаг 3/6. Выберите повторяемость:", reply_markup=repeat_options_keyboard())
    await state.set_state(AddEventStates.repeat_mode)


@router.callback_query(AddEventStates.repeat_mode, F.data.startswith("add_repeat:"))
async def add_repeat(callback: CallbackQuery, state: FSMContext) -> None:
    mode = callback.data.split(":")[1]
    if mode == "everyday":
        await _to_reminder_step(callback.message, state, [0, 1, 2, 3, 4, 5, 6])
    elif mode == "weekdays":
        await _to_reminder_step(callback.message, state, [0, 1, 2, 3, 4])
    elif mode == "weekend":
        async with SessionLocal() as session:
            user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        await _to_reminder_step(callback.message, state, user.weekend_days if user else [5, 6])
    else:
        selected = set()
        if mode == "single":
            await state.update_data(single_day_only=True)
        await callback.message.answer(
            "Выберите дни недели и нажмите Готово:",
            reply_markup=weekday_toggle_keyboard(selected_days=selected, prefix="add_day"),
        )
        await state.update_data(selected_days=[])
        await state.set_state(AddEventStates.custom_days)
    await callback.answer()


@router.callback_query(AddEventStates.custom_days, F.data.startswith("add_day:"))
async def add_custom_days(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("selected_days", []))
    single_day_only = bool(data.get("single_day_only", False))

    if token == "done":
        if not selected:
            await callback.answer("Выберите хотя бы один день", show_alert=True)
            return
        await _to_reminder_step(callback.message, state, sorted(selected))
        await callback.answer()
        return

    day = int(token)
    if single_day_only:
        selected = {day}
    else:
        if day in selected:
            selected.remove(day)
        else:
            selected.add(day)
    await state.update_data(selected_days=sorted(selected))
    await callback.message.edit_reply_markup(
        reply_markup=weekday_toggle_keyboard(selected_days=selected, prefix="add_day")
    )
    await callback.answer()


async def _to_reminder_step(message: Message, state: FSMContext, weekdays: list[int]) -> None:
    await state.update_data(weekdays=weekdays)
    await message.answer("Шаг 4/6. Настройка напоминаний:", reply_markup=reminder_options_keyboard())
    await state.set_state(AddEventStates.reminder)


@router.callback_query(AddEventStates.reminder, F.data.startswith("add_reminder:"))
async def add_reminder(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    reminder = None if token == "none" else int(token)
    await state.update_data(reminder_minutes=reminder)
    await _render_preview(callback.message, state)
    await state.set_state(AddEventStates.confirm)
    await callback.answer()


async def _render_preview(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    start = data["start_time"][:5]
    end = f"-{data['end_time'][:5]}" if data.get("end_time") else ""
    reminder_label = "без напоминаний" if data.get("reminder_minutes") is None else f"за {data['reminder_minutes']} мин"
    weekdays_text = format_weekdays(data["weekdays"])

    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(data["telegram_id"])
        service = ScheduleService(EventRepository(session))
        from datetime import time

        start_t = time.fromisoformat(data["start_time"])
        end_t = time.fromisoformat(data["end_time"]) if data.get("end_time") else None
        conflicts = await service.check_conflicts(
            user_id=user.id,
            weekdays=data["weekdays"],
            start_time=start_t,
            end_time=end_t,
        )
    await state.update_data(has_conflict=conflicts.has_conflict)
    conflict_text = ""
    if conflicts.has_conflict:
        conflict_lines = [f"- {c.title} {c.start_time.strftime('%H:%M')}" for c in conflicts.conflicts[:5]]
        conflict_text = "\n\n⚠️ Конфликт с:\n" + "\n".join(conflict_lines)

    text = (
        "Шаг 5/6. Проверьте мероприятие:\n"
        f"Название: {data['title']}\n"
        f"Время: {start}{end}\n"
        f"Дни: {weekdays_text}\n"
        f"Напоминания: {reminder_label}"
        f"{conflict_text}"
    )
    await message.answer(text, reply_markup=add_confirm_keyboard(conflicts.has_conflict))


@router.callback_query(AddEventStates.confirm, F.data.startswith("add_confirm:"))
async def add_confirm(callback: CallbackQuery, state: FSMContext) -> None:
    action = callback.data.split(":")[1]
    if action in {"cancel"}:
        await state.clear()
        await callback.message.answer("Добавление отменено.", reply_markup=get_main_menu())
        await callback.answer()
        return
    if action == "edit_time":
        await callback.message.answer("Введите новое время:")
        await state.set_state(AddEventStates.time_range)
        await callback.answer()
        return

    data = await state.get_data()
    if data.get("has_conflict") and action != "force_save":
        await callback.answer("Есть конфликт. Выберите действие.", show_alert=True)
        return
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        event_repo = EventRepository(session)
        from datetime import time

        await event_repo.create(
            user_id=user.id,
            title=data["title"],
            category_id=data.get("category_id"),
            start_time=time.fromisoformat(data["start_time"]),
            end_time=time.fromisoformat(data["end_time"]) if data.get("end_time") else None,
            weekdays=data["weekdays"],
            reminder_minutes=data.get("reminder_minutes"),
        )
        await session.commit()
    await state.clear()
    await callback.message.answer("Мероприятие сохранено ✅", reply_markup=get_main_menu())
    await callback.answer()
