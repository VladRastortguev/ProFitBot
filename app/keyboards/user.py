from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

def user_main_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📝 Заполнить анкету",
                    callback_data="questionnaire:start"
                )
            ]
        ]
    )

def choice_keyboard(question_id: int, options: list[str]):
    buttons = []

    for index, option in enumerate(options):
        buttons.append([
            InlineKeyboardButton(
                text=option,
                callback_data=f"qanswer:{question_id}:{index}"
            )
        ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)