from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database.db import SessionLocal
from app.database.repositories import EventRepository, UserRepository
from app.keyboards.event_keyboards import (
    edit_event_actions_keyboard,
    events_pick_keyboard,
    reminder_options_keyboard,
    weekday_toggle_keyboard,
)
from app.keyboards.schedule_keyboards import weekday_pick_keyboard
from app.states.edit_event import EditEventStates
from app.utils.time_parser import parse_time_or_interval

router = Router(name="edit_event")


@router.message(Command("edit"))
@router.message(lambda message: message.text == "✏️ Редактировать")
async def edit_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Выберите день для редактирования:",
        reply_markup=weekday_pick_keyboard(prefix="edit_pick_day"),
    )
    await state.set_state(EditEventStates.pick_day)


@router.callback_query(EditEventStates.pick_day, F.data.startswith("edit_pick_day:"))
async def edit_pick_day(callback: CallbackQuery, state: FSMContext) -> None:
    day = int(callback.data.split(":")[1])
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.message.answer("Сначала запустите /start")
            await callback.answer()
            return
        events = await EventRepository(session).list_for_user_weekday(user.id, day)
    if not events:
        await callback.message.answer("На этот день нет активных мероприятий.")
        await callback.answer()
        return
    await callback.message.answer("Выберите мероприятие:", reply_markup=events_pick_keyboard(events))
    await state.update_data(pick_day=day)
    await state.set_state(EditEventStates.pick_event)
    await callback.answer()


@router.callback_query(EditEventStates.pick_event, F.data.startswith("edit_pick_event:"))
async def edit_pick_event(callback: CallbackQuery, state: FSMContext) -> None:
    event_id = int(callback.data.split(":")[1])
    await state.update_data(event_id=event_id)
    await callback.message.answer(
        "Выберите действие:",
        reply_markup=edit_event_actions_keyboard(event_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("edit_action:"))
async def edit_action(callback: CallbackQuery, state: FSMContext) -> None:
    _, action, event_id_raw = callback.data.split(":")
    event_id = int(event_id_raw)
    await state.update_data(event_id=event_id)

    if action == "title":
        await callback.message.answer("Введите новое название:")
        await state.set_state(EditEventStates.edit_title)
    elif action == "time":
        await callback.message.answer("Введите новое время (07:00 или 07:00-07:30):")
        await state.set_state(EditEventStates.edit_time)
    elif action == "days":
        async with SessionLocal() as session:
            event = await EventRepository(session).get_by_id(event_id)
        selected = set(event.weekdays if event else [])
        await state.update_data(selected_days=sorted(selected))
        await callback.message.answer(
            "Выберите дни:",
            reply_markup=weekday_toggle_keyboard(selected, prefix="edit_days"),
        )
        await state.set_state(EditEventStates.edit_days)
    elif action == "reminder":
        await callback.message.answer(
            "Выберите напоминание:",
            reply_markup=reminder_options_keyboard(prefix="edit_reminder"),
        )
        await state.set_state(EditEventStates.edit_reminder)
    elif action == "toggle":
        async with SessionLocal() as session:
            repo = EventRepository(session)
            event = await repo.get_by_id(event_id)
            if event:
                await repo.update(event, is_active=not event.is_active)
                await session.commit()
                await callback.message.answer("Активность мероприятия изменена.")
    elif action == "delete":
        async with SessionLocal() as session:
            repo = EventRepository(session)
            event = await repo.get_by_id(event_id)
            if event:
                await repo.delete(event)
                await session.commit()
                await callback.message.answer("Мероприятие удалено.")
    elif action == "copy":
        async with SessionLocal() as session:
            event = await EventRepository(session).get_by_id(event_id)
        selected = set(event.weekdays if event else [])
        await state.update_data(copy_days=sorted(selected))
        await callback.message.answer(
            "Выберите дни для копии:",
            reply_markup=weekday_toggle_keyboard(selected, prefix="edit_copy_days"),
        )
        await state.set_state(EditEventStates.copy_days)
    elif action == "back":
        await callback.message.answer("Вернитесь к /edit для выбора другого события.")
    await callback.answer()


@router.message(EditEventStates.edit_title)
async def edit_title(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    event_id = data["event_id"]
    async with SessionLocal() as session:
        repo = EventRepository(session)
        event = await repo.get_by_id(event_id)
        if event:
            await repo.update(event, title=message.text.strip())
            await session.commit()
    await state.clear()
    await message.answer("Название обновлено.")


@router.message(EditEventStates.edit_time)
async def edit_time(message: Message, state: FSMContext) -> None:
    try:
        start, end = parse_time_or_interval(message.text)
    except ValueError as exc:
        await message.answer(f"Ошибка: {exc}")
        return
    data = await state.get_data()
    event_id = data["event_id"]
    async with SessionLocal() as session:
        repo = EventRepository(session)
        event = await repo.get_by_id(event_id)
        if event:
            await repo.update(event, start_time=start, end_time=end)
            await session.commit()
    await state.clear()
    await message.answer("Время обновлено.")


@router.callback_query(EditEventStates.edit_days, F.data.startswith("edit_days:"))
async def edit_days(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("selected_days", []))
    if token == "done":
        if not selected:
            await callback.answer("Выберите хотя бы один день", show_alert=True)
            return
        async with SessionLocal() as session:
            repo = EventRepository(session)
            event = await repo.get_by_id(data["event_id"])
            if event:
                await repo.update(event, weekdays=sorted(selected))
                await session.commit()
        await state.clear()
        await callback.message.answer("Дни обновлены.")
        await callback.answer()
        return
    day = int(token)
    if day in selected:
        selected.remove(day)
    else:
        selected.add(day)
    await state.update_data(selected_days=sorted(selected))
    await callback.message.edit_reply_markup(
        reply_markup=weekday_toggle_keyboard(selected, prefix="edit_days")
    )
    await callback.answer()


@router.callback_query(EditEventStates.copy_days, F.data.startswith("edit_copy_days:"))
async def edit_copy_days(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("copy_days", []))
    if token == "done":
        async with SessionLocal() as session:
            repo = EventRepository(session)
            event = await repo.get_by_id(data["event_id"])
            if event and selected:
                merged = sorted(set(event.weekdays).union(selected))
                await repo.update(event, weekdays=merged)
                await session.commit()
        await state.clear()
        await callback.message.answer("Копирование на выбранные дни выполнено.")
        await callback.answer()
        return
    day = int(token)
    if day in selected:
        selected.remove(day)
    else:
        selected.add(day)
    await state.update_data(copy_days=sorted(selected))
    await callback.message.edit_reply_markup(
        reply_markup=weekday_toggle_keyboard(selected, prefix="edit_copy_days")
    )
    await callback.answer()


@router.callback_query(EditEventStates.edit_reminder, F.data.startswith("edit_reminder:"))
async def edit_reminder(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    value = None if token == "none" else int(token)
    data = await state.get_data()
    async with SessionLocal() as session:
        repo = EventRepository(session)
        event = await repo.get_by_id(data["event_id"])
        if event:
            await repo.update(event, reminder_minutes=value)
            await session.commit()
    await state.clear()
    await callback.message.answer("Напоминание обновлено.")
    await callback.answer()
