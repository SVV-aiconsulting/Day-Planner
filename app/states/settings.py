from aiogram.fsm.state import State, StatesGroup


class SettingsStates(StatesGroup):
    week_start = State()
    weekend_days = State()
    timezone = State()
    reminder = State()
    weekly_time = State()
    delete_all_confirm = State()
    category_create = State()
    category_rename = State()
