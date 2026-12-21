from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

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
        "Добро пожаловать!\n\n"
        "Для продолжения заполните анкету.",
        reply_markup=user_main_keyboard()
    )
