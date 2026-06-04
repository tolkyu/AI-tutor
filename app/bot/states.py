from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    waiting_level = State()


class Dialog(StatesGroup):
    active = State()


class Test(StatesGroup):
    answering = State()


class Flashcard(StatesGroup):
    reviewing = State()


class UserSettings(StatesGroup):
    waiting_notification_time = State()
