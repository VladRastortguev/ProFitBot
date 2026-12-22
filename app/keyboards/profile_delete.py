from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

def profile_delete_menu():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Удалить профиль и измерения",
                    callback_data="profile:delete:profile"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Удалить все персональные данные",
                    callback_data="profile:delete:all"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отмена",
                    callback_data="profile:open"
                )
            ]
        ]
    )

def profile_delete_confirm(mode: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Да, удалить",
                    callback_data=f"profile:delete_confirm:{mode}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Нет, отменить",
                    callback_data="profile:delete_cancel"
                )
            ]
        ]
    )

