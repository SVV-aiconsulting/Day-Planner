from __future__ import annotations

from datetime import date, timedelta

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.database.db import SessionLocal
from app.database.repositories import EventRepository, UserRepository
from app.keyboards.main_menu import get_main_menu
from app.services.schedule_service import ScheduleService
from app.texts import CANCELLED_TEXT

router = Router(name="menu")


@router.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(CANCELLED_TEXT, reply_markup=get_main_menu())


@router.message(lambda message: message.text == "📅 Сегодня")
@router.message(Command("today"))
async def today_from_menu(message: Message) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user is None:
            await message.answer("Сначала запустите /start")
            return
        service = ScheduleService(EventRepository(session))
        await message.answer(await service.render_day(user.id, date.today()))


@router.message(lambda message: message.text == "🗓 Неделя")
@router.message(Command("week"))
async def week_from_menu(message: Message) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user is None:
            await message.answer("Сначала запустите /start")
            return
        service = ScheduleService(EventRepository(session))
        await message.answer(await service.render_week(user))


@router.message(Command("tomorrow"))
async def tomorrow_command(message: Message) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user is None:
            await message.answer("Сначала запустите /start")
            return
        service = ScheduleService(EventRepository(session))
        await message.answer(await service.render_day(user.id, date.today() + timedelta(days=1)))
