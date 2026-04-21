from aiogram import Router

from app.handlers import add_event, edit_event, errors, help, menu, schedule, settings, start


def get_routers() -> list[Router]:
    return [
        errors.router,
        start.router,
        help.router,
        menu.router,
        schedule.router,
        add_event.router,
        edit_event.router,
        settings.router,
    ]
