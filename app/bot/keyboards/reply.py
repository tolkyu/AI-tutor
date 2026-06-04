from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

REMOVE_KEYBOARD = ReplyKeyboardRemove()


def main_menu_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📚 Урок"), KeyboardButton(text="📝 Словник")],
            [KeyboardButton(text="💬 Діалог"), KeyboardButton(text="🧪 Тест")],
            [KeyboardButton(text="🃏 Картки"), KeyboardButton(text="📊 Прогрес")],
            [KeyboardButton(text="❓ Запитати викладача"), KeyboardButton(text="⚙️ Налаштування")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Оберіть дію або задайте питання...",
    )


def stop_dialog_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🛑 Завершити діалог")]],
        resize_keyboard=True,
        input_field_placeholder="Пиши по-німецьки...",
    )
