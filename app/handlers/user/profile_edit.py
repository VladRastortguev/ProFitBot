from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command

from app.database.engine import async_session
from app.database.models import User, GoalPriority

from app.states.profile_states import ProfileEdit, ProfilePhoto

from app.keyboards.profile_edit import (
    GOALS,
    EXPERIENCE_OPTIONS,
    LOCATION_OPTIONS,
    DAYS,
    EQUIPMENT,
    profile_edit_keyboard,
    edit_input_keyboard,
    edit_single_choice_keyboard,
    edit_multi_choice_keyboard,
    edit_primary_goal_keyboard,
    edit_secondary_goals_keyboard,
)

from app.keyboards.user import profile_keyboard

from app.services.profile_service import (
    get_or_create_user_profile,
    get_user_goals,
    update_user_profile,
    set_user_goals,
    validate_profile_value,
    update_profile_photo
)

from app.handlers.user.profile import build_profile_text


router = Router()

async def send_message(event, text, reply_markup=None):
    message = (
        event.message
        if isinstance(event, CallbackQuery)
        else event
    )

    await message.answer(
        text,
        reply_markup=reply_markup
    )

async def load_profile_data(user_id: int):
    async with async_session() as session:
        profile = await get_or_create_user_profile(
            session,
            user_id
        )

        goals = await get_user_goals(
            session,
            user_id
        )

        values = {
            "preferred_name": profile.preferred_name,
            "age": profile.age,
            "height_cm": profile.height_cm,
            "current_weight_kg": profile.current_weight_kg,
            "target_weight_kg": profile.target_weight_kg,
            "experience_level": (
                profile.experience_level.value
                if profile.experience_level else None
            ),
            "training_location": (
                profile.training_location.value
                if profile.training_location else None
            ),
            "workouts_per_week": profile.workouts_per_week,
            "session_duration_minutes": (
                profile.session_duration_minutes
            ),
            "preferred_training_days": (
                profile.preferred_training_days or []
            ),
            "equipment": profile.equipment or [],
        }

        primary_goal = next(
            (
                goal.goal_type.value
                for goal in goals
                if goal.priority == GoalPriority.PRIMARY
            ),
            None
        )

        secondary_goals = [
            goal.goal_type.value
            for goal in goals
            if goal.priority == GoalPriority.SECONDARY
        ]

        return values, primary_goal, secondary_goals

async def show_profile(event, db_user):
    async with async_session() as session:
        profile = await get_or_create_user_profile(
            session,
            db_user.id
        )

        goals = await get_user_goals(
            session,
            db_user.id
        )

        text = build_profile_text(
            db_user,
            profile,
            goals
        )

    await send_message(
        event,
        text,
        profile_keyboard()
    )

async def finish_profile_section(
    event,
    state: FSMContext,
    db_user: User,
    success_message: str,
):
    data = await state.get_data()

    updates = data.get("edit_updates", {})

    if updates:
        async with async_session() as session:
            await update_user_profile(
                session,
                db_user.id,
                updates
            )

    await state.clear()

    await send_message(
        event,
        f"✅ {success_message}\n\n"
        "Актуальные данные профиля:",
    )

    await show_profile(event, db_user)

async def start_edit_section(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User,
):
    await state.clear()

    values, primary_goal, secondary_goals = (
        await load_profile_data(db_user.id)
    )

    await state.update_data(
        current_values=values,
        edit_updates={},
        primary_goal=primary_goal,
        secondary_goals=secondary_goals,
        selected_days=list(
            values["preferred_training_days"]
        ),
        selected_equipment=list(
            values["equipment"]
        )
    )

@router.callback_query(F.data == "profile:edit")
async def open_profile_edit(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.answer(
        "⚙️ Редактирование профиля\n\n"
        "Выбери раздел, который хочешь изменить:",
        reply_markup=profile_edit_keyboard()
    )

    await callback.answer()

PERSONAL_FIELDS = [
    (
        "preferred_name",
        ProfileEdit.preferred_name,
        "Как к тебе обращаться?",
        ""
    ),
    (
        "age",
        ProfileEdit.age,
        "Сколько тебе лет?",
        " лет"
    ),
    (
        "height_cm",
        ProfileEdit.height_cm,
        "Укажи рост в сантиметрах.",
        " см"
    ),
    (
        "current_weight_kg",
        ProfileEdit.current_weight_kg,
        "Укажи текущий вес в килограммах.",
        " кг"
    ),
    (
        "target_weight_kg",
        ProfileEdit.target_weight_kg,
        "Укажи желаемый вес в килограммах.",
        " кг"
    ),
]


def format_value(value):
    if value is None:
        return "Не указано"

    return str(value)

async def ask_personal_field(
    event,
    state: FSMContext,
    index: int,
    db_user: User
):
    if index >= len(PERSONAL_FIELDS):
        await finish_profile_section(
            event,
            state,
            db_user,
            "Личные данные обновлены."
        )
        return

    data = await state.get_data()
    values = data.get("current_values", {})

    field, state_value, question, suffix = PERSONAL_FIELDS[index]

    await state.set_state(state_value)

    current = values.get(field)

    await send_message(
        event,
        f"{question}\n\n"
        f"Текущее значение: "
        f"{format_value(current)}{suffix}\n\n"
        "Отправь новое значение, пропусти шаг "
        "или очисти поле.",
        edit_input_keyboard()
    )

@router.callback_query(
    F.data == "profile:edit:personal"
)
async def start_personal_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await start_edit_section(
        callback,
        state,
        db_user
    )

    await ask_personal_field(
        callback,
        state,
        0
    )

    await callback.answer()

async def process_personal_field(
    message: Message,
    state: FSMContext,
    index: int,
    db_user: User
):
    field = PERSONAL_FIELDS[index][0]

    try:
        value = validate_profile_value(
            field,
            (message.text or "").strip()
        )
    except ValueError as error:
        await message.answer(
            f"Некорректное значение: {error}\n\n"
            "Попробуй ещё раз.",
            reply_markup=edit_input_keyboard()
        )
        return

    data = await state.get_data()
    updates = data.get("edit_updates", {})

    updates[field] = value

    await state.update_data(edit_updates=updates)

    await ask_personal_field(
        message,
        state,
        index + 1,
        db_user
    )

@router.message(ProfileEdit.preferred_name)
async def edit_preferred_name(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_personal_field(message, state, 0, db_user)

@router.message(ProfileEdit.age)
async def edit_age(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_personal_field(message, state, 1, db_user)

@router.message(ProfileEdit.height_cm)
async def edit_height(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_personal_field(message, state, 2, db_user)

@router.message(ProfileEdit.current_weight_kg)
async def edit_current_weight(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_personal_field(message, state, 3, db_user)

@router.message(ProfileEdit.target_weight_kg)
async def edit_target_weight(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_personal_field(message, state, 4, db_user)

@router.callback_query(
    F.data == "profile:edit:goals"
)
async def start_goals_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await start_edit_section(
        callback,
        state,
        db_user
    )

    await state.set_state(ProfileEdit.primary_goal)

    data = await state.get_data()
    primary = data.get("primary_goal")

    await callback.message.answer(
        "🎯 Выбери основную цель.\n\n"
        "Она будет главным приоритетом "
        "при формировании тренировочного плана.",
        reply_markup=edit_primary_goal_keyboard(primary)
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:primary:")
)
async def edit_primary_goal(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in GOALS:
        await callback.answer(
            "Неизвестная цель.",
            show_alert=True
        )
        return

    data = await state.get_data()

    secondary = data.get("secondary_goals", [])

    # Основная цель не может оставаться второстепенной.
    secondary = [
        goal for goal in secondary
        if goal != value
    ]

    await state.update_data(
        primary_goal=value,
        secondary_goals=secondary
    )

    await state.set_state(ProfileEdit.secondary_goals)

    await callback.message.answer(
        "Теперь выбери второстепенные цели.\n\n"
        "Можно выбрать несколько или не выбирать ничего.",
        reply_markup=edit_secondary_goals_keyboard(secondary)
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:secondary:toggle:")
)
async def toggle_edit_secondary_goal(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in GOALS:
        await callback.answer(
            "Неизвестная цель.",
            show_alert=True
        )
        return

    data = await state.get_data()

    primary = data.get("primary_goal")
    secondary = list(data.get("secondary_goals", []))

    if value == primary:
        await callback.answer(
            "Основная цель не может быть второстепенной.",
            show_alert=True
        )
        return

    if value in secondary:
        secondary.remove(value)
    else:
        secondary.append(value)

    await state.update_data(
        secondary_goals=secondary
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_secondary_goals_keyboard(secondary)
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile_edit:secondary:clear"
)
async def clear_edit_secondary_goals(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        secondary_goals=[]
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_secondary_goals_keyboard([])
    )

    await callback.answer(
        "Второстепенные цели очищены."
    )

@router.callback_query(
    F.data == "profile_edit:secondary:done"
)
async def finish_edit_goals(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    data = await state.get_data()

    primary = data.get("primary_goal")
    secondary = data.get("secondary_goals", [])

    if not primary:
        await callback.answer(
            "Необходимо выбрать основную цель.",
            show_alert=True
        )
        return

    async with async_session() as session:
        await set_user_goals(
            session,
            db_user.id,
            primary,
            secondary
        )

    await state.clear()

    await show_profile(callback, db_user)

    await callback.answer(
        "Цели сохранены."
    )

async def ask_training_experience(
    event,
    state: FSMContext
):
    data = await state.get_data()
    current = data.get("current_values", {}).get(
        "experience_level"
    )

    await state.set_state(ProfileEdit.experience_level)

    await send_message(
        event,
        "🏋️ Какой у тебя уровень тренировочного опыта?",
        edit_single_choice_keyboard(
            "experience",
            EXPERIENCE_OPTIONS,
            current
        )
    )

async def ask_training_location(
    event,
    state: FSMContext
):
    data = await state.get_data()
    current = data.get("current_values", {}).get(
        "training_location"
    )

    await state.set_state(ProfileEdit.training_location)

    await send_message(
        event,
        "Где ты планируешь тренироваться?",
        edit_single_choice_keyboard(
            "location",
            LOCATION_OPTIONS,
            current
        )
    )

async def ask_workouts_per_week(
    event,
    state: FSMContext
):
    data = await state.get_data()
    current = data.get("current_values", {}).get(
        "workouts_per_week"
    )

    await state.set_state(ProfileEdit.workouts_per_week)

    await send_message(
        event,
        "Сколько тренировок в неделю ты планируешь?\n\n"
        f"Текущее значение: {format_value(current)}\n"
        "Допустимый диапазон: 1–7.",
        edit_input_keyboard()
    )

async def ask_session_duration(
    event,
    state: FSMContext
):
    data = await state.get_data()
    current = data.get("current_values", {}).get(
        "session_duration_minutes"
    )

    await state.set_state(
        ProfileEdit.session_duration_minutes
    )

    await send_message(
        event,
        "Сколько минут ты готов(а) уделять одной тренировке?\n\n"
        f"Текущее значение: {format_value(current)} мин.\n"
        "Допустимый диапазон: 15–240 минут.",
        edit_input_keyboard()
    )

@router.callback_query(
    F.data == "profile:edit:training"
)
async def start_training_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await start_edit_section(
        callback,
        state,
        db_user
    )

    await ask_training_experience(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:experience:")
)
async def edit_experience(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in EXPERIENCE_OPTIONS:
        await callback.answer(
            "Неизвестный уровень.",
            show_alert=True
        )
        return

    data = await state.get_data()
    updates = data.get("edit_updates", {})

    updates["experience_level"] = value

    await state.update_data(
        edit_updates=updates
    )

    await ask_training_location(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:location:")
)
async def edit_training_location(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in LOCATION_OPTIONS:
        await callback.answer(
            "Неизвестное место.",
            show_alert=True
        )
        return

    data = await state.get_data()
    updates = data.get("edit_updates", {})

    updates["training_location"] = value

    await state.update_data(
        edit_updates=updates
    )

    await ask_workouts_per_week(
        callback,
        state
    )

    await callback.answer()

async def process_training_number(
    message: Message,
    state: FSMContext,
    field: str,
    next_step,
    db_user: User
):
    try:
        value = validate_profile_value(
            field,
            (message.text or "").strip()
        )
    except ValueError as error:
        await message.answer(
            f"Некорректное значение: {error}\n\n"
            "Попробуй ещё раз.",
            reply_markup=edit_input_keyboard()
        )
        return

    data = await state.get_data()
    updates = data.get("edit_updates", {})

    updates[field] = value

    await state.update_data(
        edit_updates=updates
    )

    if next_step is None:
        await finish_profile_section(
            message,
            state,
            db_user,
            "Параметры тренировок обновлены."
        )
    else:
        await next_step(message, state)

@router.message(ProfileEdit.workouts_per_week)
async def edit_workouts_per_week(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_training_number(
        message,
        state,
        "workouts_per_week",
        ask_session_duration,
        db_user
    )

@router.message(ProfileEdit.session_duration_minutes)
async def edit_session_duration(
    message: Message,
    state: FSMContext,
    db_user: User
):
    await process_training_number(
        message,
        state,
        "session_duration_minutes",
        None,
        db_user
    )

async def ask_schedule(
    event,
    state: FSMContext
):
    data = await state.get_data()
    selected = data.get("selected_days", [])

    await state.set_state(
        ProfileEdit.preferred_training_days
    )

    await send_message(
        event,
        "📅 Выбери дни, в которые предпочитаешь тренироваться.\n\n"
        "Можно выбрать несколько дней. "
        "Это предпочтительное расписание, а не обязательство.",
        edit_multi_choice_keyboard(
            "days",
            DAYS,
            selected
        )
    )

@router.callback_query(
    F.data == "profile:edit:schedule"
)
async def start_schedule_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await start_edit_section(
        callback,
        state,
        db_user
    )

    await ask_schedule(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:days:toggle:")
)
async def toggle_edit_day(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in DAYS:
        await callback.answer(
            "Неизвестный день.",
            show_alert=True
        )
        return

    data = await state.get_data()
    selected = list(data.get("selected_days", []))

    if value in selected:
        selected.remove(value)
    else:
        selected.append(value)

    await state.update_data(
        selected_days=selected
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_multi_choice_keyboard(
            "days",
            DAYS,
            selected
        )
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile_edit:days:clear"
)
async def clear_edit_days(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        selected_days=[]
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_multi_choice_keyboard(
            "days",
            DAYS,
            []
        )
    )

    await callback.answer(
        "Расписание очищено."
    )

@router.callback_query(
    F.data == "profile_edit:days:done"
)
async def finish_edit_schedule(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    data = await state.get_data()

    async with async_session() as session:
        await update_user_profile(
            session,
            db_user.id,
            {
                "preferred_training_days": data.get(
                    "selected_days",
                    []
                )
            }
        )

    await state.clear()

    await show_profile(callback, db_user)

    await callback.answer(
        "Расписание сохранено."
    )

async def ask_equipment(
    event,
    state: FSMContext
):
    data = await state.get_data()
    selected = data.get("selected_equipment", [])

    await state.set_state(ProfileEdit.equipment)

    await send_message(
        event,
        "💪 Выбери оборудование, которое тебе доступно.\n\n"
        "Можно выбрать несколько вариантов. "
        "Если тренируешься без оборудования, оставь список пустым.",
        edit_multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            selected
        )
    )

@router.callback_query(
    F.data == "profile:edit:equipment"
)
async def start_equipment_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await start_edit_section(
        callback,
        state,
        db_user
    )

    await ask_equipment(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile_edit:equipment:toggle:")
)
async def toggle_edit_equipment(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in EQUIPMENT:
        await callback.answer(
            "Неизвестный тип оборудования.",
            show_alert=True
        )
        return

    data = await state.get_data()
    selected = list(data.get("selected_equipment", []))

    if value in selected:
        selected.remove(value)
    else:
        selected.append(value)

    await state.update_data(
        selected_equipment=selected
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            selected
        )
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile_edit:equipment:clear"
)
async def clear_edit_equipment(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        selected_equipment=[]
    )

    await callback.message.edit_reply_markup(
        reply_markup=edit_multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            []
        )
    )

    await callback.answer(
        "Оборудование очищено."
    )

@router.callback_query(
    F.data == "profile_edit:equipment:done"
)
async def finish_edit_equipment(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    data = await state.get_data()

    async with async_session() as session:
        await update_user_profile(
            session,
            db_user.id,
            {
                "equipment": data.get(
                    "selected_equipment",
                    []
                )
            }
        )

    await state.clear()

    await show_profile(callback, db_user)

    await callback.answer(
        "Список оборудования сохранён."
    )

async def continue_personal_edit(
    event,
    state: FSMContext,
    db_user: User,
    index: int
):
    await ask_personal_field(
        event,
        state,
        index + 1,
        db_user
    )

@router.callback_query(
    F.data == "profile_edit:skip"
)
async def skip_edit_field(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    current_state = await state.get_state()

    personal_states = {
        ProfileEdit.preferred_name.state: 0,
        ProfileEdit.age.state: 1,
        ProfileEdit.height_cm.state: 2,
        ProfileEdit.current_weight_kg.state: 3,
        ProfileEdit.target_weight_kg.state: 4,
    }

    if current_state in personal_states:
        await continue_personal_edit(
            callback,
            state,
            db_user,
            personal_states[current_state]
        )

    elif current_state == ProfileEdit.experience_level.state:
        await ask_training_location(callback, state)

    elif current_state == ProfileEdit.training_location.state:
        await ask_workouts_per_week(callback, state)

    elif current_state == ProfileEdit.workouts_per_week.state:
        await ask_session_duration(callback, state)

    elif current_state == ProfileEdit.session_duration_minutes.state:
        await finish_profile_section(
            callback,
            state,
            db_user,
            "Параметры тренировок сохранены."
        )

    elif current_state in {
        ProfileEdit.preferred_training_days.state,
        ProfileEdit.equipment.state,
    }:
        await state.clear()

        await show_profile(callback, db_user)

    else:
        await callback.answer(
            "Этот шаг нельзя пропустить.",
            show_alert=True
        )
        return

    await callback.answer()

@router.callback_query(
    F.data == "profile_edit:clear"
)
async def clear_edit_field(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    current_state = await state.get_state()

    personal_states = {
        ProfileEdit.preferred_name.state: 0,
        ProfileEdit.age.state: 1,
        ProfileEdit.height_cm.state: 2,
        ProfileEdit.current_weight_kg.state: 3,
        ProfileEdit.target_weight_kg.state: 4,
    }

    if current_state not in personal_states:
        await callback.answer(
            "Очистить можно только отдельное личное поле.",
            show_alert=True
        )
        return

    index = personal_states[current_state]
    field = PERSONAL_FIELDS[index][0]

    data = await state.get_data()
    updates = data.get("edit_updates", {})

    updates[field] = None

    await state.update_data(
        edit_updates=updates
    )

    await continue_personal_edit(
        callback,
        state,
        db_user,
        index
    )

    await callback.answer(
        "Значение будет очищено при сохранении."
    )

@router.callback_query(
    F.data == "profile_edit:cancel"
)
async def cancel_profile_edit(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await state.clear()

    await callback.message.answer(
        "Редактирование отменено. "
        "Изменения текущего раздела не сохранены."
    )

    await show_profile(
        callback,
        db_user
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:photo:edit"
)
async def start_profile_photo_edit(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()
    await state.set_state(ProfilePhoto.waiting)

    await callback.message.answer(
        "📸 Отправь фотографию, которую хочешь "
        "использовать в качестве аватара профиля.\n\n"
        "Поддерживается обычная отправка фотографии в Telegram.\n\n"
        "Чтобы отменить действие, напиши /cancel."
    )

    await callback.answer()

@router.message(
    ProfilePhoto.waiting,
    F.photo
)
async def receive_profile_photo(
    message: Message,
    state: FSMContext,
    db_user: User
):
    photo_file_id = message.photo[-1].file_id

    async with async_session() as session:
        await update_profile_photo(
            session,
            db_user.id,
            photo_file_id
        )

    await state.clear()

    await message.answer(
        "✅ Фото профиля обновлено.",
        reply_markup=profile_keyboard()
    )


@router.callback_query(
    F.data == "profile:photo:delete"
)
async def delete_profile_photo(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await state.clear()

    async with async_session() as session:
        await update_profile_photo(
            session,
            db_user.id,
            None
        )

    await callback.message.answer(
        "Фото профиля удалено.",
        reply_markup=profile_keyboard()
    )

    await callback.answer()

@router.message(ProfilePhoto.waiting)
async def invalid_profile_photo(
    message: Message
):
    await message.answer(
        "Пожалуйста, отправь именно фотографию "
        "или напиши /cancel для отмены."
    )

@router.message(
    ProfilePhoto.waiting,
    Command("cancel")
)
async def cancel_profile_photo(
    message: Message,
    state: FSMContext
):
    await state.clear()

    await message.answer(
        "Изменение фотографии отменено.",
        reply_markup=profile_keyboard()
    )