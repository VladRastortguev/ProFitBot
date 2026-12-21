from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

def admin_questions_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="➕ Создать вопрос",
                    callback_data="question:create"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📋 Спиоск вопросов",
                    callback_data="question:list"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data="admin:back"    
                )
            ]
        ]
    )

def question_type_keyboard():

    return InlineKeyboardMarkup(
        inline_keyboard = [
            [
                InlineKeyboardButton(
                    text="Текстовый",
                    callback_data="type:TEXT"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Числовой",
                    callback_data="type:NUMBER"
                )    
            ],
            [
                InlineKeyboardButton(
                    text="Выбор варианта",
                    callback_data="type:CHOICE"
                )     
            ]
        ]
    )