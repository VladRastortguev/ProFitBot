from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.states.question_states import CreateQuestionStates
from app.database.engine import async_session
from app.database.models import User, QuestionType

from app.services.question_service import (
    create_question,
    get_all_questions,
    deactivate_question
)

from app.keyboards.admin import (
    admin_questions_keyboard,
    question_type_keyboard
)

from app.filters.is_admin import IsAdmin

router = Router()

router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

@router.callback_query(F.data == "question:create")
async def create_question_state(callback: CallbackQuery, state: FSMContext):
    await state.clear()

    await state.set_state(CreateQuestionStates.waiting_for_text)

    await callback.message.answer(
        "Введите текст нового вопроса:"
    )

    await callback.answer()

@router.message(CreateQuestionStates.waiting_for_text)
async def question_text_handler(message: Message, state: FSMContext):
    text = (message.text or "").strip()

    if not text:
        await message.answer("Введите не пустой текст вопроса!")
        return

    if len(text) > 150 :
        await message.answer("Текст слишком длинный. Максимум 150 символов!")
        return

    await state.update_data(question_text=text)

    await state.set_state(CreateQuestionStates.waiting_for_type)

    await message.answer(
        "Выберите тип вопроса:",
        reply_markup=question_type_keyboard()
    )

@router.callback_query(
    CreateQuestionStates.waiting_for_type,
    F.data.startswith("type:")
)
async def question_type_handler(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):

    raw_type = callback.data.split(":", 1)[1]

    try:
        question_type = QuestionType(raw_type)
    except ValueError:
        await callback.answer(
            "Неизвестный тип вопроса!",
            show_alert=True
        )
        return

    await state.update_data(
        question_type=question_type.value
    )

    if question_type == QuestionType.CHOICE:

        await state.set_state(
            CreateQuestionStates.waiting_for_options
        )

        await callback.message.answer(
            "Введите варианты ответа.\n\n"
            "Каждый вариант указывайте с новой строки\n\n"
            "Например:\n"
            "Начинающий.\n"
            "Средний.\n"
            "Продвинутый."
        )

    else:

        data = await state.get_data()

        async with async_session() as session:

            await create_question(
                session=session,
                text=data["question_text"],
                question_type=question_type,
                created_by=db_user.id
            )

        await state.clear()

        await callback.message.answer(
            "Вопрос успешно создан!",
            reply_markup=admin_questions_keyboard()
        )

    await callback.answer()

@router.message(CreateQuestionStates.waiting_for_options)
async def question_options_handler(
    message:Message,
    state: FSMContext,
    db_user: User
):

    options = [
        item.strip()
        for item in (message.text or "").splitlines()
        if item.strip()
    ]

    if len(options) < 2:
        await message.answer(
            "Необходимо указать минимум два варианта."
        )
        return

    if len(options) > 10:
        await message.answer(
            "Максимальное количество вариантов - 10"
        )
        return

    if any(len(option) > 100 for option in options):
        await message.answer(
            "Каждый вариант должен содержать не более 100 символов."
        )
        return

    if len(set(options)) != len(options):
        await message.answer(
            "Варианты не должны повторяться!"
        )
        return

    data = await state.get_data()

    async with async_session() as session:

        await create_question(
            session=session,
            text=data["question_text"],
            question_type=QuestionType.CHOICE,
            created_by=db_user.id,
            options=options
        )

    await state.clear()

    await message.answer(
        "Вопрос успешно создан!",
        reply_markup=admin_questions_keyboard()
    )

@router.callback_query(F.data == "question:list")
async def questions_list(
    callback: CallbackQuery
):

    async with async_session() as session:

        questions = await get_all_questions(session)

        if not questions:
            await callback.message.answer(
                "Вопросов пока нет."
            )
            await callback.answer()
            return

        for question in questions:

            status = "Активен" if question.is_active else "Отключён"

            text = (
                f"Вопрос №{question.id}\n"
                f"Позиция: {question.position}\n"
                f"Тип: {question.question_type.value}\n"
                f"Статус: {status}\n\n"
                f"{question.text}"
            )

            if question.options:
                text += "\n\nВарианты:\n"
                text += "\n".join(
                    f"• {option}"
                    for option in question.options
                )

            if question.is_active:

                from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

                keyboard = InlineKeyboardMarkup(
                    inline_keyboard=[
                        [
                            InlineKeyboardButton(
                                text="Отключить вопрос",
                                callback_data=f"question:off:{question.id}"
                            )
                        ]
                    ]
                )

            else:
                keyboard = None

            await callback.message.answer(
                text,
                reply_markup=keyboard
            )

    await callback.answer()

@router.callback_query(F.data.startsswith("question:off:"))
async def question_deactivate_handler(
    callback: CallbackQuery
):

    question_id = int(callback.data.split(":")[-1])

    async with async_session() as session:

        result = await deactivate_question(
            session,
            question_id
        )

    if result:
        await callback.message.edit_reply_markup(
            reply_markup=None
        )

        await callback.answer("Вопрос отключён")
    else:
        await callback.answer(
            "Вопрос не найден",
            show_alert=True
        )
