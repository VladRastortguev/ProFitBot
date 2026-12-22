from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)

def measurements_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Добавить измерение",
                    callback_data="measurement:add"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Вернуться в профиль",
                    callback_data="profile:open"
                )
            ],
        ]
    )

def measurement_delete_keyboard(measurement_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Удалить эту запись",
                    callback_data=f"measurement:delete:{measurement_id}"
                )
            ]
        ]
    )

def measurement_delete_confirm_keyboard(measurement_id: int):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Да, удалить",
                    callback_data=(
                        f"measurement:delete_confirm:{measurement_id}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отмена",
                    callback_data="measurement:delete_cancel"
                )
            ],
        ]
    )

def measurement_input_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data="measurement:skip"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отменить",
                    callback_data="measurement:cancel"
                )
            ],
        ]
    )