from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from app.keyboards.main_menu import get_main_menu
from app.texts import HELP_TEXT

router = Router(name="help")


@router.message(Command("help"))
@router.message(lambda message: message.text == "❓ Помощь")
async def help_handler(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=get_main_menu())

