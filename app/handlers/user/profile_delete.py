from aiogram import Router, F
from aiogram.types import CallbackQuery

from app.database.engine import async_session
from app.database.models import User

from app.keyboards.profile_delete import (
    profile_delete_menu,
    profile_delete_confirm,
)

from app.keyboards.user import profile_keyboard

from app.services.profile_service import (
    delete_profile_only,
    delete_all_user_personal_data,
)


router = Router()

DELETE_MODES = {
    "profile": (
        "профиль, цели, фотография и история измерений"
    ),
    "all": (
        "все персональные данные, включая профиль, "
        "цели, измерения и ответы динамических анкет"
    ),
}

@router.callback_query(
    F.data == "profile:delete"
)
async def open_profile_delete_menu(
    callback: CallbackQuery
):
    await callback.message.answer(
        "🗑 УПРАВЛЕНИЕ ДАННЫМИ\n\n"
        "Выбери, какие данные хочешь удалить.\n\n"
        "Удаление профиля не удаляет твою учётную "
        "запись Telegram в ProFitBot.",
        reply_markup=profile_delete_menu()
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:delete:"),
    F.data != "profile:delete:confirm:profile",
    F.data != "profile:delete:confirm:all"
)
async def ask_profile_delete_confirmation(
    callback: CallbackQuery
):
    mode = callback.data.split(":")[-1]

    if mode not in DELETE_MODES:
        await callback.answer(
            "Неизвестный вариант удаления.",
            show_alert=True
        )
        return

    description = DELETE_MODES[mode]

    await callback.message.answer(
        "⚠️ ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ\n\n"
        f"Будут удалены: {description}.\n\n"
        "Действие необратимо. Перед продолжением "
        "убедись, что действительно хочешь удалить данные.",
        reply_markup=profile_delete_confirm(mode)
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:delete_confirm:")
)
async def confirm_profile_delete(
    callback: CallbackQuery,
    db_user: User
):
    mode = callback.data.split(":")[-1]

    if mode not in DELETE_MODES:
        await callback.answer(
            "Неизвестный вариант удаления.",
            show_alert=True
        )
        return

    try:
        async with async_session() as session:

            if mode == "profile":
                await delete_profile_only(
                    session,
                    db_user.id
                )

            elif mode == "all":
                await delete_all_user_personal_data(
                    session,
                    db_user.id
                )

    except Exception:
        await callback.answer(
            "Не удалось удалить данные. Попробуй позже.",
            show_alert=True
        )
        raise

    await callback.message.answer(
        "✅ Данные успешно удалены.\n\n"
        "Твоя учётная запись Telegram сохранена. "
        "Ты можешь создать профиль заново.",
        reply_markup=profile_keyboard()
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:delete_cancel"
)
async def cancel_profile_delete(
    callback: CallbackQuery
):
    await callback.message.answer(
        "Удаление отменено. Данные не изменены.",
        reply_markup=profile_keyboard()
    )

    await callback.answer()