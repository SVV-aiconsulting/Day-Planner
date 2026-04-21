from __future__ import annotations

from datetime import time

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.database.db import SessionLocal
from app.database.repositories import CategoryRepository, EventRepository, UserRepository
from app.keyboards.event_keyboards import reminder_options_keyboard, weekday_toggle_keyboard
from app.keyboards.main_menu import get_main_menu
from app.keyboards.settings_keyboards import categories_manage_keyboard, settings_keyboard
from app.services.category_service import CategoryService
from app.states.settings import SettingsStates
from app.utils.time_parser import parse_time_or_interval
from app.services.validation_service import ValidationService

router = Router(name="settings")


async def _after_settings_step(message: Message, text: str) -> None:
    await message.answer(
        f"{text}\n\nЧто дальше:\n/settings — продолжить настройку\nили выберите действие в главном меню.",
        reply_markup=get_main_menu(),
    )


@router.message(Command("settings"))
@router.message(lambda message: message.text == "⚙️ Настройки")
async def open_settings(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Настройки:", reply_markup=settings_keyboard())


@router.callback_query(F.data == "settings:week_start")
async def settings_week_start(callback: CallbackQuery, state: FSMContext) -> None:
    kb = InlineKeyboardBuilder()
    for day in range(7):
        kb.button(text=str(day + 1), callback_data=f"settings_week_start:{day}")
    kb.adjust(4, 3)
    await callback.message.answer("Выберите первый день недели (1=Пн ... 7=Вс):", reply_markup=kb.as_markup())
    await state.set_state(SettingsStates.week_start)
    await callback.answer()


@router.callback_query(SettingsStates.week_start, F.data.startswith("settings_week_start:"))
async def settings_week_start_save(callback: CallbackQuery, state: FSMContext) -> None:
    day = int(callback.data.split(":")[1])
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        if user:
            await user_repo.update_settings(user, week_start_day=day)
            await session.commit()
    await state.clear()
    await _after_settings_step(callback.message, "Первый день недели обновлен.")
    await callback.answer()


@router.callback_query(F.data == "settings:weekend_days")
async def settings_weekend_days(callback: CallbackQuery, state: FSMContext) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
    selected = set(user.weekend_days if user else [5, 6])
    await state.update_data(selected_days=sorted(selected))
    await callback.message.answer(
        "Выберите выходные:",
        reply_markup=weekday_toggle_keyboard(selected, prefix="settings_weekend"),
    )
    await state.set_state(SettingsStates.weekend_days)
    await callback.answer()


@router.callback_query(SettingsStates.weekend_days, F.data.startswith("settings_weekend:"))
async def settings_weekend_days_save(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    data = await state.get_data()
    selected = set(data.get("selected_days", []))
    if token == "done":
        if not selected:
            await callback.answer("Нужен хотя бы 1 выходной", show_alert=True)
            return
        async with SessionLocal() as session:
            user_repo = UserRepository(session)
            user = await user_repo.get_by_telegram_id(callback.from_user.id)
            if user:
                await user_repo.update_settings(user, weekend_days=sorted(selected))
                await session.commit()
        await state.clear()
        await _after_settings_step(callback.message, "Выходные дни обновлены.")
        await callback.answer()
        return
    day = int(token)
    if day in selected:
        selected.remove(day)
    else:
        selected.add(day)
    await state.update_data(selected_days=sorted(selected))
    await callback.message.edit_reply_markup(
        reply_markup=weekday_toggle_keyboard(selected, prefix="settings_weekend")
    )
    await callback.answer()


@router.callback_query(F.data == "settings:timezone")
async def settings_timezone(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer(
        "Введите часовой пояс (например, Europe/Moscow).\nДля отмены: /cancel"
    )
    await state.set_state(SettingsStates.timezone)
    await callback.answer()


@router.message(SettingsStates.timezone)
async def settings_timezone_save(message: Message, state: FSMContext) -> None:
    try:
        timezone = ValidationService.validate_timezone(message.text.strip())
    except ValueError:
        await message.answer("Неверный timezone. Пример: Europe/Moscow")
        return
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(message.from_user.id)
        if user:
            await user_repo.update_settings(user, timezone=timezone)
            await session.commit()
    await state.clear()
    await _after_settings_step(message, "Часовой пояс обновлен.")


@router.callback_query(F.data == "settings:default_reminder")
async def settings_default_reminder(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer(
        "Выберите напоминание по умолчанию:",
        reply_markup=reminder_options_keyboard(prefix="settings_reminder"),
    )
    await state.set_state(SettingsStates.reminder)
    await callback.answer()


@router.callback_query(SettingsStates.reminder, F.data.startswith("settings_reminder:"))
async def settings_default_reminder_save(callback: CallbackQuery, state: FSMContext) -> None:
    token = callback.data.split(":")[1]
    reminder = None if token == "none" else int(token)
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        if user:
            await user_repo.update_settings(user, default_reminder_minutes=reminder)
            await session.commit()
    await state.clear()
    await _after_settings_step(callback.message, "Напоминание по умолчанию обновлено.")
    await callback.answer()


@router.callback_query(F.data == "settings:weekly_time")
async def settings_weekly_time(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer(
        "Введите время еженедельного вопроса (например, 20:00).\nДля отмены: /cancel"
    )
    await state.set_state(SettingsStates.weekly_time)
    await callback.answer()


@router.message(SettingsStates.weekly_time)
async def settings_weekly_time_save(message: Message, state: FSMContext) -> None:
    try:
        start, end = parse_time_or_interval(message.text.strip())
        if end is not None:
            raise ValueError("Нужно указать одно время")
    except ValueError as exc:
        await message.answer(f"Ошибка: {exc}")
        return
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(message.from_user.id)
        if user:
            await user_repo.update_settings(user, weekly_review_time=time(start.hour, start.minute))
            await session.commit()
    await state.clear()
    await _after_settings_step(message, "Время еженедельного вопроса обновлено.")


@router.callback_query(F.data == "settings:weekly_toggle")
async def settings_weekly_toggle(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        if user:
            new_value = not user.weekly_review_enabled
            await user_repo.update_settings(user, weekly_review_enabled=new_value)
            await session.commit()
            state = "включен" if new_value else "выключен"
            await _after_settings_step(callback.message, f"Еженедельный вопрос {state}.")
    await callback.answer()


@router.callback_query(F.data == "settings:reset")
async def settings_reset(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user_repo = UserRepository(session)
        user = await user_repo.get_by_telegram_id(callback.from_user.id)
        if user:
            await user_repo.update_settings(
                user,
                timezone="Europe/Moscow",
                week_start_day=0,
                weekend_days=[5, 6],
                default_reminder_minutes=10,
                weekly_review_enabled=True,
                weekly_review_time=time(20, 0),
            )
            await session.commit()
    await _after_settings_step(callback.message, "Настройки сброшены.")
    await callback.answer()


@router.callback_query(F.data == "settings:delete_all")
async def settings_delete_all_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer("Подтвердите удаление расписания: напишите ДА\nДля отмены: /cancel")
    await state.set_state(SettingsStates.delete_all_confirm)
    await callback.answer()


@router.message(SettingsStates.delete_all_confirm)
async def settings_delete_all(message: Message, state: FSMContext) -> None:
    if message.text.strip().upper() != "ДА":
        await _after_settings_step(message, "Удаление отменено.")
        await state.clear()
        return
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user:
            await EventRepository(session).delete_all_for_user(user.id)
            await session.commit()
    await state.clear()
    await _after_settings_step(message, "Все мероприятия удалены.")


@router.callback_query(F.data == "settings:categories")
async def settings_categories(callback: CallbackQuery) -> None:
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(callback.from_user.id)
        if user is None:
            await callback.answer()
            return
        categories = await CategoryService(CategoryRepository(session)).list_categories(user.id)
        custom = [c for c in categories if not c.is_default]
    await callback.message.answer(
        "Управление пользовательскими категориями:",
        reply_markup=categories_manage_keyboard(custom),
    )
    await callback.answer()


@router.callback_query(F.data == "settings_category:create")
async def settings_category_create(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.message.answer("Введите название новой категории:\nДля отмены: /cancel")
    await state.set_state(SettingsStates.category_create)
    await callback.answer()


@router.message(SettingsStates.category_create)
async def settings_category_create_save(message: Message, state: FSMContext) -> None:
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("Название слишком короткое.")
        return
    async with SessionLocal() as session:
        user = await UserRepository(session).get_by_telegram_id(message.from_user.id)
        if user:
            await CategoryService(CategoryRepository(session)).create_custom_category(user.id, name)
            await session.commit()
    await state.clear()
    await _after_settings_step(message, "Категория создана.")


@router.callback_query(F.data.startswith("settings_category:rename:"))
async def settings_category_rename(callback: CallbackQuery, state: FSMContext) -> None:
    category_id = int(callback.data.split(":")[2])
    await state.update_data(category_id=category_id)
    await state.set_state(SettingsStates.category_rename)
    await callback.message.answer("Введите новое имя категории:\nДля отмены: /cancel")
    await callback.answer()


@router.message(SettingsStates.category_rename)
async def settings_category_rename_save(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    category_id = data["category_id"]
    new_name = message.text.strip()
    async with SessionLocal() as session:
        repo = CategoryRepository(session)
        category = await repo.get_by_id(category_id)
        if category and not category.is_default:
            await CategoryService(repo).rename_custom_category(category, new_name)
            await session.commit()
    await state.clear()
    await _after_settings_step(message, "Категория переименована.")


@router.callback_query(F.data.startswith("settings_category:delete:"))
async def settings_category_delete(callback: CallbackQuery) -> None:
    category_id = int(callback.data.split(":")[2])
    async with SessionLocal() as session:
        repo = CategoryRepository(session)
        category = await repo.get_by_id(category_id)
        if category is None:
            await callback.answer("Категория не найдена", show_alert=True)
            return
        deleted = await CategoryService(repo).delete_custom_category(category)
        await session.commit()
    if deleted:
        await _after_settings_step(callback.message, "Категория удалена.")
    else:
        await _after_settings_step(
            callback.message,
            "Нельзя удалить категорию: она используется в активных событиях или является системной."
        )
    await callback.answer()
