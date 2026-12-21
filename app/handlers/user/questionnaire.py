from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.exceptions import TelegramBadRequest

from aiogram.dispatcher.event.bases import SkipHandler

from sqlalchemy import select

from app.database.engine import async_session
from app.database.models import (
    User,
    QuestionType,
    QuestionnaireSubmission,
    SubmissionStatus
)

from app.services.questionnaire_service import (
    start_submission,
    get_active_submission,
    get_current_question,
    save_answer
)

from app.keyboards.user import choice_keyboard

router = Router()

async def show_current_question(
    message: Message,
    submission,
    session
):

    question = await get_current_question(
        session,
        submission
    )

    if question is None:
        await message.answer(
            "Анкета завершена! Спасибо за ответы."
        )
        return

    text = (
        f"Вопрос {submission.current_index + 1} "
        f"из {len(submission.question_ids)}\n\n"
        f"{question.text}"
    )

    if question.question_type == QuestionType.CHOICE:

        await message.answer(
            text,
            reply_markup=choice_keyboard(
                question.id,
                question.options or []
            )
        )

    else:

        await message.answer(text)

@router.callback_query(F.data == "questionnaire:start")
async def questionnaire_start(
    callback: CallbackQuery,
    db_user: User
):

    async with async_session() as session:

        submission = await start_submission(
            session,
            db_user.id
        )

        if submission is None:
            await callback.message.answer(
                "Администратор ещё не добавил вопросы в анкету."
            )
            await callback.answer()
            return

        await show_current_question(
            callback.message,
            submission,
            session
        )

    await callback.answer()

@router.message(F.text)
async def questionnaire_text_answer(
    message: Message,
    db_user: User
):

    async with async_session() as session:

        submission = await get_active_submission(
            session,
            db_user.id
        )

        if submission is None:
            raise SkipHandler

        question = await get_current_question(
            session,
            submission
        )

        if question is None:
            raise SkipHandler

        if question.question_type == QuestionType.CHOICE:
            await message.answer(
                "Пожалуйста, выберите один из предложенных вариантов."
            )
            return

        answer = message.text.strip()

        if not answer:
            await message.answer("Ответ не может быть пустым.")
            return

        if question.question_type == QuestionType.NUMBER:

            try:
                number = Decimal(answer.replace(",", "."))
                if not number.is_finite():
                    raise InvalidOperation
            except InvalidOperation:
                await message.answer(
                    "Пожалуйста, введите корректное число."
                )
                return

            answer = str(number)

        saved = await save_answer(
            session,
            submission,
            question,
            answer
        )

        if not saved:
            await message.answer(
                "Не удалось сохранить ответ. Попробуйте ещё раз."
            )
            return

        if submission.status == SubmissionStatus.COMPLETED:

            await message.answer(
                "🎉 Вы успешно заполнили анкету!\n\n"
                "Спасибо за ответы."
            )

        else:

            await show_current_question(
                message,
                submission,
                session
            )

@router.callback_query(F.data.startswith("qanswer:"))
async def questionnaire_choice_answer(
    callback: CallbackQuery,
    db_user: User
):

    try:
        _, question_id_raw, option_index_raw = callback.data.split(":")

        question_id = int(question_id_raw)
        option_index = int(option_index_raw)

    except (ValueError, AttributeError):
        await callback.answer(
            "Некорректный ответ",
            show_alert=True
        )
        return

    async with async_session() as session:

        submission = await get_active_submission(
            session,
            db_user.id
        )

        if submission is None:
            await callback.answer(
                "Анкета не найдена или уже завершена.",
                show_alert=True
            )
            return

        question = await get_current_question(
            session,
            submission
        )

        if (
            question is None
            or question.id != question_id
            or question.question_type != QuestionType.CHOICE
        ):
            await callback.answer(
                "Этот вопрос уже неактуален.",
                show_alert=True
            )
            return

        options = question.options or []

        if option_index < 0 or option_index >= len(options):
            await callback.answer(
                "Такого варианта ответа нет.",
                show_alert=True
            )
            return

        answer = options[option_index]

        saved = await save_answer(
            session,
            submission,
            question,
            answer
        )

        if not saved:
            await callback.answer(
                "Не удалось сохранить ответ.",
                show_alert=True
            )
            return

        try:
            await callback.message.edit_reply_markup(
                reply_markup=None
            )
        except TelegramBadRequest:
            pass

        if submission.status == SubmissionStatus.COMPLETED:

            await callback.message.answer(
                "🎉 Вы успешно заполнили анкету!\n\n"
                "Спасибо за ответы."
            )

        else:

            await show_current_question(
                callback.message,
                submission,
                session
            )

    await callback.answer()
