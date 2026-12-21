from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery

from app.database.models import User
from app.keyboards.admin import admin_questions_keyboard
from app.filters.is_admin import IsAdmin

router = Router()

router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

@router.message(Command("admin"))
async def admin_panel(
    message: Message,
    db_user: User
):

    await message.answer(
        "⚙️ Панель администратора\n\n"
        "Выберите нужный раздел:",
        reply_markup=admin_questions_keyboard()
    )


@router.callback_query(F.data == "admin:back")
async def admin_back(
    callback: CallbackQuery
):

    await callback.message.edit_text(
        "⚙️ Панель администратора",
        reply_markup=admin_questions_keyboard()
    )

    await callback.answer()
