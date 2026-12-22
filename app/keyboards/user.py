from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

def user_main_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Мой профиль",
                    callback_data="profile:open"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📝 Дополнительная анкета",
                    callback_data="questionnaire:start"
                )
            ]
        ]
    )

def profile_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✏️ Заполнить / изменить профиль",
                    callback_data="profile:fill"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⚙️ Редактировать разделы",
                    callback_data="profile:edit"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📸 Изменить фото профиля",
                    callback_data="profile:photo:edit"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗑 Удалить фото профиля",
                    callback_data="profile:photo:delete"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📊 История измерений",
                    callback_data="profile:measurements"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🗑 Управление данными профиля",
                    callback_data="profile:delete"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Главное меню",
                    callback_data="menu:open"
                )
            ],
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