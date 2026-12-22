from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery

from app.database.models import User
from app.keyboards.user import user_main_keyboard


router = Router()

@router.message(CommandStart())
async def start_handler(
    message: Message,
    db_user: User
):
    await message.answer(
        f"Привет, {db_user.first_name}!\n\n"
        "Добро пожаловать в ProFitBot!\n\n"
        "Твой персональный фитнес-помощник. "
        "Выбери нужный раздел:",
        reply_markup=user_main_keyboard()
    )


@router.callback_query(F.data == "menu:open")
async def open_main_menu(
    callback: CallbackQuery
):
    await callback.message.answer(
        "🏠 Главное меню\n\nВыбери нужный раздел:",
        reply_markup=user_main_keyboard()
    )

    await callback.answer()