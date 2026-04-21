from aiogram.fsm.state import State, StatesGroup


class AddEventStates(StatesGroup):
    choose_category = State()
    custom_title = State()
    time_range = State()
    repeat_mode = State()
    custom_days = State()
    reminder = State()
    confirm = State()

