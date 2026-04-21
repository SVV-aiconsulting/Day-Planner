from aiogram.fsm.state import State, StatesGroup


class EditEventStates(StatesGroup):
    pick_day = State()
    pick_event = State()
    edit_title = State()
    edit_time = State()
    edit_days = State()
    edit_reminder = State()
    copy_days = State()

