from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.database.engine import async_session
from app.database.models import (
    User,
    GoalPriority,
    FitnessGoalType,
)

from app.states.profile_states import ProfileSetup

from app.keyboards.profile_setup import (
    GOALS,
    EXPERIENCE_OPTIONS,
    LOCATION_OPTIONS,
    DAYS,
    EQUIPMENT,
    input_keyboard,
    primary_goal_keyboard,
    secondary_goals_keyboard,
    single_choice_keyboard,
    multi_choice_keyboard,
)

from app.keyboards.user import profile_keyboard

from app.services.profile_service import (
    get_or_create_user_profile,
    get_user_goals,
    update_user_profile,
    set_user_goals,
    validate_profile_value,
)

from app.handlers.user.profile import build_profile_text


router = Router()

def get_enum_value(value):
    if value is None:
        return None

    return value.value

def format_value(value):
    if value is None:
        return None

    if isinstance(value, Decimal):
        return format(value, "f")

    return str(value)

async def answer_event(event, text, reply_markup=None):
    """
    Отправляет сообщение как из Message,
    так и из CallbackQuery.
    """

    message = event.message if isinstance(event, CallbackQuery) else event

    await message.answer(
        text,
        reply_markup=reply_markup
    )

async def get_current_values(session, user_id: int):
    profile = await get_or_create_user_profile(
        session,
        user_id
    )

    goals = await get_user_goals(
        session,
        user_id
    )

    primary_goal = None
    secondary_goals = []

    for goal in goals:
        if goal.priority == GoalPriority.PRIMARY:
            primary_goal = goal.goal_type.value
        else:
            secondary_goals.append(goal.goal_type.value)

    current_values = {
        "preferred_name": profile.preferred_name,
        "age": profile.age,
        "height_cm": profile.height_cm,
        "current_weight_kg": profile.current_weight_kg,
        "target_weight_kg": profile.target_weight_kg,
        "experience_level": get_enum_value(
            profile.experience_level
        ),
        "training_location": get_enum_value(
            profile.training_location
        ),
        "workouts_per_week": profile.workouts_per_week,
        "session_duration_minutes": profile.session_duration_minutes,
    }

    return (
        current_values,
        primary_goal,
        secondary_goals,
        list(profile.preferred_training_days or []),
        list(profile.equipment or [])
    )

def current_value_text(state_data, field, suffix=""):
    current = state_data.get("current_values", {}).get(field)

    if current is None:
        return ""

    return f"\nТекущее значение: {current}{suffix}"

async def ask_preferred_name(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.preferred_name)

    await answer_event(
        event,
        "Шаг 1 из 13. Как к тебе обращаться?"
        + current_value_text(data, "preferred_name")
        + "\n\nВведи имя или пропусти этот шаг.",
        input_keyboard()
    )

async def ask_age(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.age)

    await answer_event(
        event,
        "Шаг 2 из 13. Сколько тебе лет?"
        + current_value_text(data, "age", " лет")
        + "\n\nДопустимый возраст: от 13 до 100 лет.",
        input_keyboard()
    )

async def ask_height(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.height_cm)

    await answer_event(
        event,
        "Шаг 3 из 13. Укажи свой рост в сантиметрах."
        + current_value_text(data, "height_cm", " см")
        + "\n\nНапример: 180 или 172.5.",
        input_keyboard()
    )

async def ask_current_weight(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.current_weight_kg)

    await answer_event(
        event,
        "Шаг 4 из 13. Укажи свой текущий вес в килограммах."
        + current_value_text(data, "current_weight_kg", " кг")
        + "\n\nНапример: 82 или 74.5.",
        input_keyboard()
    )

async def ask_target_weight(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.target_weight_kg)

    await answer_event(
        event,
        "Шаг 5 из 13. Какой вес ты хотел(а) бы иметь?"
        + current_value_text(data, "target_weight_kg", " кг")
        + "\n\nЭто необязательное поле.",
        input_keyboard()
    )

async def ask_primary_goal(event, state):
    data = await state.get_data()

    selected = data.get("primary_goal")

    selected_label = GOALS.get(selected, "Пока не выбрана")

    await state.set_state(ProfileSetup.primary_goal)

    await answer_event(
        event,
        "Шаг 6 из 13. Выбери свою основную фитнес-цель.\n\n"
        f"Текущая основная цель: {selected_label}\n\n"
        "Основная цель будет главным ориентиром "
        "при составлении тренировочной программы.",
        primary_goal_keyboard(selected)
    )

async def ask_secondary_goals(event, state):
    data = await state.get_data()

    selected = data.get("secondary_goals", [])

    await state.set_state(ProfileSetup.secondary_goals)

    await answer_event(
        event,
        "Шаг 7 из 13. Выбери второстепенные цели.\n\n"
        "Можно выбрать несколько целей или оставить список пустым.\n"
        "Нажми «Готово», когда закончишь.",
        secondary_goals_keyboard(selected)
    )

async def ask_experience(event, state):
    data = await state.get_data()

    selected = data.get("current_values", {}).get(
        "experience_level"
    )

    selected_label = EXPERIENCE_OPTIONS.get(
        selected,
        "Не указан"
    )

    await state.set_state(ProfileSetup.experience_level)

    await answer_event(
        event,
        "Шаг 8 из 13. Какой у тебя опыт тренировок?\n\n"
        f"Текущий уровень: {selected_label}",
        single_choice_keyboard(
            "experience",
            EXPERIENCE_OPTIONS,
            selected
        )
    )

async def ask_location(event, state):
    data = await state.get_data()

    selected = data.get("current_values", {}).get(
        "training_location"
    )

    selected_label = LOCATION_OPTIONS.get(
        selected,
        "Не указано"
    )

    await state.set_state(ProfileSetup.training_location)

    await answer_event(
        event,
        "Шаг 9 из 13. Где ты планируешь тренироваться?\n\n"
        f"Текущее место: {selected_label}",
        single_choice_keyboard(
            "location",
            LOCATION_OPTIONS,
            selected
        )
    )

async def ask_workouts_per_week(event, state):
    data = await state.get_data()

    await state.set_state(ProfileSetup.workouts_per_week)

    await answer_event(
        event,
        "Шаг 10 из 13. Сколько тренировок в неделю "
        "ты планируешь проводить?"
        + current_value_text(data, "workouts_per_week")
        + "\n\nУкажи число от 1 до 7.",
        input_keyboard()
    )

async def ask_session_duration(event, state):
    data = await state.get_data()

    await state.set_state(
        ProfileSetup.session_duration_minutes
    )

    await answer_event(
        event,
        "Шаг 11 из 13. Сколько времени ты готов(а) "
        "уделять одной тренировке?"
        + current_value_text(
            data,
            "session_duration_minutes",
            " мин."
        )
        + "\n\nУкажи число минут от 15 до 240.",
        input_keyboard()
    )

async def ask_training_days(event, state):
    data = await state.get_data()

    selected = data.get("selected_days", [])

    await state.set_state(
        ProfileSetup.preferred_training_days
    )

    await answer_event(
        event,
        "Шаг 12 из 13. Выбери предпочтительные дни тренировок.\n\n"
        "Можно выбрать несколько дней. "
        "Это предпочтения, а не обязательное расписание.",
        multi_choice_keyboard(
            "days",
            DAYS,
            selected
        )
    )

async def ask_equipment(event, state):
    data = await state.get_data()

    selected = data.get("selected_equipment", [])

    await state.set_state(ProfileSetup.equipment)

    await answer_event(
        event,
        "Шаг 13 из 13. Какое оборудование у тебя есть?\n\n"
        "Выбери все подходящие варианты. "
        "Если ничего нет, можно оставить список пустым.",
        multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            selected
        )
    )

async def finish_profile(event, state, db_user: User):
    data = await state.get_data()

    updates = data.get("profile_updates", {})

    primary_goal = data.get("primary_goal")
    secondary_goals = data.get("secondary_goals", [])

    if not primary_goal:
        await answer_event(
            event,
            "Сначала необходимо выбрать основную цель."
        )
        await ask_primary_goal(event, state)
        return

    try:
        async with async_session() as session:

            profile = await update_user_profile(
                session,
                db_user.id,
                updates
            )

            goals = await set_user_goals(
                session,
                db_user.id,
                primary_goal,
                secondary_goals
            )

    except ValueError as error:
        await answer_event(
            event,
            f"Не удалось сохранить профиль: {error}"
        )
        return

    await state.clear()

    text = (
        "✅ Профиль успешно сохранён!\n\n"
        + build_profile_text(db_user, profile, goals)
    )

    await answer_event(
        event,
        text,
        profile_keyboard()
    )

@router.callback_query(F.data == "profile:fill")
async def start_profile_setup(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await state.clear()

    async with async_session() as session:
        (
            current_values,
            primary_goal,
            secondary_goals,
            selected_days,
            selected_equipment
        ) = await get_current_values(
            session,
            db_user.id
        )

    await state.update_data(
        current_values=current_values,
        profile_updates={},
        primary_goal=primary_goal,
        secondary_goals=secondary_goals,
        selected_days=selected_days,
        selected_equipment=selected_equipment
    )

    await ask_preferred_name(callback, state)

    await callback.answer()

async def save_text_field(
    message: Message,
    state: FSMContext,
    field_name: str,
    next_step
):
    value = (message.text or "").strip()

    try:
        normalized = validate_profile_value(
            field_name,
            value
        )
    except ValueError as error:
        await message.answer(
            f"Некорректное значение: {error}\n\n"
            "Попробуй ещё раз или пропусти поле."
        )
        return

    data = await state.get_data()
    updates = data.get("profile_updates", {})

    updates[field_name] = normalized

    await state.update_data(
        profile_updates=updates
    )

    await next_step(message, state)

@router.message(ProfileSetup.preferred_name)
async def process_preferred_name(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "preferred_name",
        ask_age
    )

@router.message(ProfileSetup.age)
async def process_age(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "age",
        ask_height
    )

@router.message(ProfileSetup.height_cm)
async def process_height(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "height_cm",
        ask_current_weight
    )

@router.message(ProfileSetup.current_weight_kg)
async def process_current_weight(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "current_weight_kg",
        ask_target_weight
    )

@router.message(ProfileSetup.target_weight_kg)
async def process_target_weight(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "target_weight_kg",
        ask_primary_goal
    )

@router.message(ProfileSetup.workouts_per_week)
async def process_workouts_per_week(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "workouts_per_week",
        ask_session_duration
    )

@router.message(ProfileSetup.session_duration_minutes)
async def process_session_duration(
    message: Message,
    state: FSMContext
):
    await save_text_field(
        message,
        state,
        "session_duration_minutes",
        ask_training_days
    )

@router.callback_query(F.data == "profile:cancel")
async def cancel_profile_setup(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await callback.message.answer(
        "Заполнение профиля отменено.\n"
        "Ранее сохранённые данные не изменены.",
        reply_markup=profile_keyboard()
    )

    await callback.answer()

@router.callback_query(F.data == "profile:skip")
async def skip_profile_field(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    current_state = await state.get_state()

    if current_state == ProfileSetup.preferred_name.state:
        next_step = ask_age

    elif current_state == ProfileSetup.age.state:
        next_step = ask_height

    elif current_state == ProfileSetup.height_cm.state:
        next_step = ask_current_weight

    elif current_state == ProfileSetup.current_weight_kg.state:
        next_step = ask_target_weight

    elif current_state == ProfileSetup.target_weight_kg.state:
        next_step = ask_primary_goal

    elif current_state == ProfileSetup.experience_level.state:
        next_step = ask_location

    elif current_state == ProfileSetup.training_location.state:
        next_step = ask_workouts_per_week

    elif current_state == ProfileSetup.workouts_per_week.state:
        next_step = ask_session_duration

    elif current_state == ProfileSetup.session_duration_minutes.state:
        next_step = ask_training_days

    elif current_state == ProfileSetup.preferred_training_days.state:
        next_step = ask_equipment

    elif current_state == ProfileSetup.equipment.state:
        await finish_profile(
            callback,
            state,
            db_user
        )

        await callback.answer()
        return

    else:
        await callback.answer(
            "Этот шаг нельзя пропустить.",
            show_alert=True
        )
        return

    await next_step(callback, state)

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:primary:")
)
async def select_primary_goal(
    callback: CallbackQuery,
    state: FSMContext
):
    goal_value = callback.data.split(":")[-1]

    if goal_value not in GOALS:
        await callback.answer(
            "Неизвестная цель.",
            show_alert=True
        )
        return

    data = await state.get_data()

    secondary_goals = data.get(
        "secondary_goals",
        []
    )

    secondary_goals = [
        goal for goal in secondary_goals
            if goal != goal_value
    ]

    await state.update_data(
        primary_goal=goal_value,
        secondary_goals=secondary_goals
    )

    await ask_secondary_goals(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:secondary:toggle:")
)
async def toggle_secondary_goal(
    callback: CallbackQuery,
    state: FSMContext
):
    goal_value = callback.data.split(":")[-1]

    if goal_value not in GOALS:
        await callback.answer(
            "Неизвестная цель.",
            show_alert=True
        )
        return

    data = await state.get_data()

    selected = list(
        data.get("secondary_goals", [])
    )

    primary_goal = data.get("primary_goal")

    if goal_value == primary_goal:
        await callback.answer(
            "Основную цель нельзя выбрать второстепенной.",
            show_alert=True
        )
        return

    if goal_value in selected:
        selected.remove(goal_value)
    else:
        selected.append(goal_value)

    await state.update_data(
        secondary_goals=selected
    )

    await callback.message.edit_reply_markup(
        reply_markup=secondary_goals_keyboard(selected)
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:secondary:done"
)
async def finish_secondary_goals(
    callback: CallbackQuery,
    state: FSMContext
):
    await ask_experience(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:secondary:clear"
)
async def clear_secondary_goals(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        secondary_goals=[]
    )

    await ask_experience(
        callback,
        state
    )

    await callback.answer()


@router.callback_query(
    F.data.startswith("profile:experience:")
)
async def select_experience(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in EXPERIENCE_OPTIONS:
        await callback.answer(
            "Неизвестный уровень подготовки.",
            show_alert=True
        )
        return

    data = await state.get_data()
    updates = data.get("profile_updates", {})

    updates["experience_level"] = value

    await state.update_data(
        profile_updates=updates
    )

    await ask_location(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:location:")
)
async def select_training_location(
    callback: CallbackQuery,
    state: FSMContext
):
    value = callback.data.split(":")[-1]

    if value not in LOCATION_OPTIONS:
        await callback.answer(
            "Неизвестное место тренировок.",
            show_alert=True
        )
        return

    data = await state.get_data()
    updates = data.get("profile_updates", {})

    updates["training_location"] = value

    await state.update_data(
        profile_updates=updates
    )

    await ask_workouts_per_week(
        callback,
        state
    )

    await callback.answer()


@router.callback_query(
    F.data.startswith("profile:days:toggle:")
)
async def toggle_training_day(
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

    selected = list(
        data.get("selected_days", [])
    )

    if value in selected:
        selected.remove(value)
    else:
        selected.append(value)

    await state.update_data(
        selected_days=selected
    )

    await callback.message.edit_reply_markup(
        reply_markup=multi_choice_keyboard(
            "days",
            DAYS,
            selected
        )
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:days:clear"
)
async def clear_training_days(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        selected_days=[]
    )

    await callback.message.edit_reply_markup(
        reply_markup=multi_choice_keyboard(
            "days",
            DAYS,
            []
        )
    )

    await callback.answer(
        "Выбор дней очищен."
    )


@router.callback_query(
    F.data == "profile:days:done"
)
async def finish_training_days(
    callback: CallbackQuery,
    state: FSMContext
):
    data = await state.get_data()
    updates = data.get("profile_updates", {})

    updates["preferred_training_days"] = data.get(
        "selected_days",
        []
    )

    await state.update_data(
        profile_updates=updates
    )

    await ask_equipment(
        callback,
        state
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("profile:equipment:toggle:")
)
async def toggle_equipment(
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

    selected = list(
        data.get("selected_equipment", [])
    )

    if value in selected:
        selected.remove(value)
    else:
        selected.append(value)

    await state.update_data(
        selected_equipment=selected
    )

    await callback.message.edit_reply_markup(
        reply_markup=multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            selected
        )
    )

    await callback.answer()

@router.callback_query(
    F.data == "profile:equipment:clear"
)
async def clear_equipment(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.update_data(
        selected_equipment=[]
    )

    await callback.message.edit_reply_markup(
        reply_markup=multi_choice_keyboard(
            "equipment",
            EQUIPMENT,
            []
        )
    )

    await callback.answer(
        "Список оборудования очищен."
    )

@router.callback_query(
    F.data == "profile:equipment:done"
)
async def finish_equipment(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    data = await state.get_data()
    updates = data.get("profile_updates", {})

    updates["equipment"] = data.get(
        "selected_equipment",
        []
    )

    await state.update_data(
        profile_updates=updates
    )

    await finish_profile(
        callback,
        state,
        db_user
    )

    await callback.answer()