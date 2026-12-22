from aiogram import Router, F
from aiogram.types import CallbackQuery

from app.database.engine import async_session
from app.database.models import User, GoalPriority

from app.services.profile_service import (
    get_or_create_user_profile,
    get_user_goals,
    get_profile_completion,
    get_profile_warnings
)

from app.keyboards.user import profile_keyboard


router = Router()

GOAL_LABELS = {
    "WEIGHT_LOSS": "Похудение",
    "MUSCLE_GAIN": "Набор мышечной массы",
    "MAINTENANCE": "Поддержание формы",
    "STRENGTH": "Развитие силы",
    "ENDURANCE": "Развитие выносливости",
    "GENERAL_FITNESS": "Общая физическая подготовка",
    "FLEXIBILITY": "Гибкость и мобильность",
}

EXPERIENCE_LABELS = {
    "BEGINNER": "Начинающий",
    "INTERMEDIATE": "Средний",
    "ADVANCED": "Продвинутый",
}

LOCATION_LABELS = {
    "HOME": "Дома",
    "GYM": "В тренажёрном зале",
    "OUTDOORS": "На улице",
    "MIXED": "В разных местах",
}

DAY_LABELS = {
    "mon": "Понедельник",
    "tue": "Вторник",
    "wed": "Среда",
    "thu": "Четверг",
    "fri": "Пятница",
    "sat": "Суббота",
    "sun": "Воскресенье",
}

def format_number(value):
    if value is None:
        return "Не указано"

    result = format(value, "f")

    if "." in result:
        result = result.rstrip("0").rstrip(".")

    return result

def get_enum_value(value):
    if value is None:
        return None

    return value.value

def format_goals(goals):
    primary_goal = None
    secondary_goals = []

    for goal in goals:
        goal_name = GOAL_LABELS.get(
            goal.goal_type.value,
            goal.goal_type.value
        )

        if goal.priority == GoalPriority.PRIMARY:
            primary_goal = goal_name
        else:
            secondary_goals.append(goal_name)

    lines = [
        f"⭐ Основная цель: {primary_goal or 'Не указана'}"
    ]

    if secondary_goals:
        lines.append(
            "🎯 Второстепенные цели:\n"
            + "\n".join(f"• {goal}" for goal in secondary_goals)
        )
    else:
        lines.append(
            "🎯 Второстепенные цели: Не указаны"
        )

    return "\n".join(lines)

def build_profile_text(user, profile, goals):
    preferred_name = (
        profile.preferred_name
        or user.first_name
    )

    experience = get_enum_value(profile.experience_level)
    location = get_enum_value(profile.training_location)

    experience_text = (
        EXPERIENCE_LABELS.get(experience, "Не указано")
        if experience else "Не указано"
    )

    location_text = (
        LOCATION_LABELS.get(location, "Не указано")
        if location else "Не указано"
    )

    if profile.preferred_training_days:
        days = [
            DAY_LABELS.get(day, day)
            for day in profile.preferred_training_days
        ]
        days_text = ", ".join(days)
    else:
        days_text = "Не указано"

    equipment_text = (
        ", ".join(profile.equipment)
        if profile.equipment
        else "Не указано"
    )

    text = (
        f"👤 МОЙ ПРОФИЛЬ\n\n"
        f"Имя: {preferred_name}\n"
        f"Возраст: {profile.age or 'Не указан'}\n"
        f"Рост: {format_number(profile.height_cm)} см\n"
        f"Текущий вес: {format_number(profile.current_weight_kg)} кг\n"
        f"Желаемый вес: {format_number(profile.target_weight_kg)} кг\n\n"
        f"🎯 ЦЕЛИ\n"
        f"{format_goals(goals)}\n\n"
        f"🏋️ ТРЕНИРОВКИ\n"
        f"Опыт: {experience_text}\n"
        f"Место: {location_text}\n"
        f"Тренировок в неделю: "
        f"{profile.workouts_per_week or 'Не указано'}\n"
        f"Продолжительность: "
        f"{profile.session_duration_minutes or 'Не указана'} мин.\n"
        f"Предпочитаемые дни: {days_text}\n"
        f"Оборудование: {equipment_text}"
    )

    return text

@router.callback_query(F.data == "profile:open")
async def open_profile(
    callback: CallbackQuery,
    db_user: User
):
    async with async_session() as session:

        profile = await get_or_create_user_profile(
            session,
            db_user.id
        )

        goals = await get_user_goals(
            session,
            db_user.id
        )

        completion = await get_profile_completion(
            session,
            db_user.id
        )

        warnings = await get_profile_warnings(
            session,
            db_user.id
        )

        profile_text = build_profile_text(
            db_user,
            profile,
            goals
        )

        profile_text += (
            "\n\n📊 ЗАПОЛНЕННОСТЬ ПРОФИЛЯ\n"
            f"{completion['percentage']}% "
            f"({completion['filled_count']}/"
            f"{completion['total_count']})"
        )

        if completion["is_complete"]:
            profile_text += (
                "\n✅ Все обязательные данные заполнены."
            )
        else:
            profile_text += (
                "\nНе хватает:\n"
                + "\n".join(
                    f"• {field}"
                    for field in completion["missing_fields"]
                )
            )

        if warnings:
            profile_text += "\n\n⚠️ ПРОВЕРЬ ДАННЫЕ\n"

            profile_text += "\n".join(
                f"• {warning}"
                for warning in warnings
            )

        if completion["optional_fields"]:
            profile_text += (
                "\n\nДополнительно можно указать:\n"
                + "\n".join(
                    f"• {field}"
                    for field in completion["optional_fields"]
                )
            )            

        photo_file_id = profile.photo_file_id

    await callback.message.answer(
        profile_text,
        reply_markup=profile_keyboard()
    )

    if photo_file_id:
        await callback.message.answer_photo(
            photo=photo_file_id,
            caption="Фото профиля"
        )

    await callback.answer()