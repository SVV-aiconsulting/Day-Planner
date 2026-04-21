from __future__ import annotations

import logging

from aiogram import Router
from aiogram.types import ErrorEvent

logger = logging.getLogger(__name__)
router = Router(name="errors")


@router.error()
async def global_error_handler(event: ErrorEvent) -> bool:
    logger.exception("Unhandled update error", exc_info=event.exception)
    update = event.update
    if update.message:
        await update.message.answer(
            "Произошла ошибка при обработке запроса. Попробуйте еще раз позже."
        )
    elif update.callback_query:
        await update.callback_query.message.answer(
            "Что-то пошло не так. Попробуйте повторить действие."
        )
        await update.callback_query.answer()
    return True

