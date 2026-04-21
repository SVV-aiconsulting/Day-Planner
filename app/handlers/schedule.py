from __future__ import annotations

from datetime import date, timedelta

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from app.database.db import SessionLocal
from app.database.repositories import EventRepository, UserRepository
from app.keyboards.main_menu import get_main_menu
from app.keyboards.schedule_keyboards import schedule_menu_keyboard, weekday_pick_keyboard
from app.services.schedule_service import ScheduleService

router = Router(name="schedule")


@router.message(Command("schedule"))
async def schedule_menu(message: Message) -> None:
    await message.answer("Меню расписания:", reply_markup=schedule_menu_keyboard())


@router.callback_query(F.data == "schedule:today")
async def schedule_today(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.message.answer("Сначала запустите /start", reply_markup=get_main_menu())
            await callback.answer()
            return
        text = await ScheduleService(EventRepository(session)).render_day(user.id, date.today())
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "schedule:tomorrow")
async def schedule_tomorrow(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.message.answer("Сначала запустите /start")
            await callback.answer()
            return
        text = await ScheduleService(EventRepository(session)).render_day(
            user.id, date.today() + timedelta(days=1)
        )
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "schedule:week")
async def schedule_week(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.message.answer("Сначала запустите /start")
            await callback.answer()
            return
        text = await ScheduleService(EventRepository(session)).render_week(user)
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "schedule:pick_day")
async def schedule_pick_day(callback: CallbackQuery) -> None:
    await callback.message.answer(
        "Выберите день недели:",
        reply_markup=weekday_pick_keyboard(prefix="schedule_day_pick"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("schedule_day_pick:"))
async def schedule_show_day(callback: CallbackQuery) -> None:
    weekday = int(callback.data.split(":")[1])
    today = date.today()
    days_ahead = (weekday - today.weekday()) % 7
    target = today + timedelta(days=days_ahead)
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.message.answer("Сначала запустите /start")
            await callback.answer()
            return
        text = await ScheduleService(EventRepository(session)).render_day(user.id, target)
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "schedule:add")
async def schedule_add_shortcut(callback: CallbackQuery) -> None:
    await callback.message.answer("Используйте /add или кнопку ➕ Добавить.")
    await callback.answer()


@router.callback_query(F.data == "schedule:edit")
async def schedule_edit_shortcut(callback: CallbackQuery) -> None:
    await callback.message.answer("Используйте /edit или кнопку ✏️ Редактировать.")
    await callback.answer()


@router.callback_query(F.data == "weekly_review:keep")
async def weekly_keep(callback: CallbackQuery) -> None:
    await callback.message.answer("Ок, оставляем расписание без изменений.")
    await callback.answer()


@router.callback_query(F.data == "weekly_review:edit")
async def weekly_edit(callback: CallbackQuery) -> None:
    await callback.message.answer("Откройте /edit для корректировки расписания.")
    await callback.answer()


@router.callback_query(F.data == "weekly_review:view_week")
async def weekly_view_week(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is not None:
            text = await ScheduleService(EventRepository(session)).render_week(user)
            await callback.message.answer(text)
    await callback.answer()


@router.callback_query(F.data == "weekly_review:disable")
async def weekly_disable(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        if user is not None:
            await user_repo.update_settings(user, weekly_review_enabled=False)
            await session.commit()
    await callback.message.answer("Еженедельный вопрос отключен.")
    await callback.answer()

