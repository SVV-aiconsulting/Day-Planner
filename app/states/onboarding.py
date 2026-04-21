from aiogram.fsm.state import State, StatesGroup


class OnboardingStates(StatesGroup):
    week_start = State()
    weekend_days = State()
    timezone = State()
    default_reminder_enabled = State()
    reminder_minutes = State()

