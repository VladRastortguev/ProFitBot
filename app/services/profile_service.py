from decimal import Decimal, InvalidOperation
from typing import Any
from datetime import datetime, timezone
from sqlalchemy import select, delete, desc

from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    User,
    UserProfile,
    UserGoal,
    UserAnswer,
    QuestionnaireSubmission,
    BodyMeasurement,
    TrainingExperience,
    TrainingLocation,
    FitnessGoalType,
    GoalPriority,
)

PROFILE_FIELDS = {
    "preferred_name",
    "age",
    "height_cm",
    "current_weight_kg",
    "target_weight_kg",
    "experience_level",
    "training_location",
    "workouts_per_week",
    "session_duration_minutes",
    "preferred_training_days",
    "equipment",
}

INTEGER_LIMITS = {
    "age": (13, 100),
    "workouts_per_week": (1, 7),
    "session_duration_minutes": (15, 240),
}

DECIMAL_LIMITS = {
    "height_cm": (Decimal("80"), Decimal("250")),
    "current_weight_kg": (Decimal("20"), Decimal("400")),
    "target_weight_kg": (Decimal("20"), Decimal("400")),
}

ENUM_FIELDS = {
    "experience_level": TrainingExperience,
    "training_location": TrainingLocation,
}

WEEKDAYS = {
    "mon", "tue", "wed", "thu", "fri", "sat", "sun"
}

def validate_enum(enum_class, value, field_name):
    if isinstance(value, enum_class):
        return value

    try:
        return enum_class(str(value).upper())
    except ValueError as exc:
        available = ", ".join(item.value for item in enum_class)
        raise ValueError(
            f"Недопустимое значение {field_name}. "
            f"Допустимые значения: {available}"
        ) from exc

def validate_profile_value(field_name: str, value: Any):
    if value is None:
        return None

    if field_name in INTEGER_LIMITS:
        if isinstance(value, bool):
            raise ValueError(f"{field_name} должно быть целым числом.")

        try:
            normalized = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"{field_name} должно быть целым числом."
            ) from exc

        if str(value).strip() != str(normalized):
            raise ValueError(f"{field_name} должно быть целым числом.")

        minimum, maximum = INTEGER_LIMITS[field_name]

        if not minimum <= normalized <= maximum:
            raise ValueError(
                f"{field_name}: допустимый диапазон "
                f"от {minimum} до {maximum}."
            )

        return normalized

    if field_name in DECIMAL_LIMITS:
        try:
            normalized = Decimal(str(value).replace(",", "."))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(
                f"{field_name} должно быть числом."
            ) from exc

        if not normalized.is_finite():
            raise ValueError(f"{field_name} должно быть конечным числом.")

        minimum, maximum = DECIMAL_LIMITS[field_name]

        if not minimum <= normalized <= maximum:
            raise ValueError(
                f"{field_name}: допустимый диапазон "
                f"от {minimum} до {maximum}."
            )

        return normalized

    if field_name in ENUM_FIELDS:
        return validate_enum(
            ENUM_FIELDS[field_name],
            value,
            field_name
        )

    if field_name == "preferred_name":
        normalized = str(value).strip()

        if not normalized:
            return None

        if len(normalized) > 80:
            raise ValueError(
                "Предпочитаемое имя не должно превышать 80 символов."
            )

        return normalized

    if field_name in {"preferred_training_days", "equipment"}:
        if not isinstance(value, (list, tuple, set)):
            raise ValueError(f"{field_name} должно быть списком.")

        normalized = list(
            dict.fromkeys(
                str(item).strip().lower()
                for item in value
            )
        )

        if any(not item for item in normalized):
            raise ValueError(
                f"{field_name} не может содержать пустые значения."
            )

        if field_name == "preferred_training_days":
            invalid_days = set(normalized) - WEEKDAYS

            if invalid_days:
                raise ValueError(
                    "Неизвестные дни недели: "
                    + ", ".join(sorted(invalid_days))
                )

        return normalized

    raise ValueError(f"Неизвестное поле профиля: {field_name}")

async def get_user_profile(
    session: AsyncSession,
    user_id: int
) -> UserProfile | None:

    result = await session.execute(
        select(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    return result.scalar_one_or_none()

async def get_or_create_user_profile(
    session: AsyncSession,
    user_id: int
) -> UserProfile:

    profile = await get_user_profile(session, user_id)

    if profile is not None:
        return profile

    user = await session.get(User, user_id)

    if user is None:
        raise ValueError("Пользователь не найден.")

    profile = UserProfile(user_id=user_id)

    session.add(profile)

    await session.commit()
    await session.refresh(profile)

    return profile

async def update_user_profile(
    session: AsyncSession,
    user_id: int,
    updates: dict[str, Any]
) -> UserProfile:

    unknown_fields = set(updates) - PROFILE_FIELDS

    if unknown_fields:
        raise ValueError(
            "Неизвестные поля профиля: "
            + ", ".join(sorted(unknown_fields))
        )

    normalized_updates = {
        field: validate_profile_value(field, value)
        for field, value in updates.items()
    }

    profile = await get_or_create_user_profile(
        session,
        user_id
    )

    old_weight = profile.current_weight_kg
    old_height = profile.height_cm

    for field, value in normalized_updates.items():
        setattr(profile, field, value)

    weight_changed = (
        "current_weight_kg" in normalized_updates
        and old_weight != profile.current_weight_kg
    )

    height_changed = (
        "height_cm" in normalized_updates
        and old_height != profile.height_cm
    )

    if (
        (weight_changed or height_changed)
        and (
            profile.current_weight_kg is not None
            or profile.height_cm is not None
        )
    ):
        session.add(
            BodyMeasurement(
                user_id=user_id,
                weight_kg=profile.current_weight_kg,
                height_cm=profile.height_cm,
                source="PROFILE_UPDATE"
            )
        )

    try:
        await session.commit()
        await session.refresh(profile)

    except Exception:
        await session.rollback()
        raise

    return profile

async def get_user_goals(
    session: AsyncSession,
    user_id: int
) -> list[UserGoal]:

    result = await session.execute(
        select(UserGoal).where(
            UserGoal.user_id == user_id
        )
    )

    goals = list(result.scalars().all())

    return sorted(
        goals,
        key=lambda goal: (
            0 if goal.priority == GoalPriority.PRIMARY else 1,
            goal.created_at
        )
    )

async def set_user_goals(
    session: AsyncSession,
    user_id: int,
    primary_goal: FitnessGoalType | str,
    secondary_goals: list[FitnessGoalType | str] | None = None
) -> list[UserGoal]:

    user = await session.get(User, user_id)

    if user is None:
        raise ValueError("Пользователь не найден.")

    primary = validate_enum(
        FitnessGoalType,
        primary_goal,
        "primary_goal"
    )

    secondary = [
        validate_enum(
            FitnessGoalType,
            goal,
            "secondary_goal"
        )
        for goal in (secondary_goals or [])
    ]

    if primary in secondary:
        raise ValueError(
            "Основная цель не может одновременно быть второстепенной."
        )

    if len(secondary) != len(set(secondary)):
        raise ValueError(
            "Второстепенные цели не должны повторяться."
        )

    try:
        await session.execute(
            delete(UserGoal).where(
                UserGoal.user_id == user_id
            )
        )

        await session.flush()

        session.add(
            UserGoal(
                user_id=user_id,
                goal_type=primary,
                priority=GoalPriority.PRIMARY
            )
        )

        for goal in secondary:
            session.add(
                UserGoal(
                    user_id=user_id,
                    goal_type=goal,
                    priority=GoalPriority.SECONDARY
                )
            )

        await session.commit()

    except Exception:
        await session.rollback()
        raise

    return await get_user_goals(session, user_id)

REQUIRED_PROFILE_FIELDS = {
    "age": "Возраст",
    "height_cm": "Рост",
    "current_weight_kg": "Текущий вес",
    "experience_level": "Опыт тренировок",
    "training_location": "Место тренировок",
    "workouts_per_week": "Количество тренировок в неделю",
    "session_duration_minutes": "Продолжительность тренировки",
}

async def get_profile_completion(
    session: AsyncSession,
    user_id: int
) -> dict:

    profile = await get_user_profile(
        session,
        user_id
    )

    goals = await get_user_goals(
        session,
        user_id
    )

    if profile is None:
        return {
            "percentage": 0,
            "is_complete": False,
            "missing_fields": [
                "Профиль ещё не заполнен"
            ],
            "filled_count": 0,
            "total_count": len(REQUIRED_PROFILE_FIELDS) + 1
        }

    values = {
        "age": profile.age,
        "height_cm": profile.height_cm,
        "current_weight_kg": profile.current_weight_kg,
        "experience_level": profile.experience_level,
        "training_location": profile.training_location,
        "workouts_per_week": profile.workouts_per_week,
        "session_duration_minutes": (
            profile.session_duration_minutes
        ),
    }

    missing_fields = []

    for field, label in REQUIRED_PROFILE_FIELDS.items():
        if values[field] is None:
            missing_fields.append(label)

    if not any(
        goal.priority == GoalPriority.PRIMARY
        for goal in goals
    ):
        missing_fields.append("Основная фитнес-цель")

    total_count = len(REQUIRED_PROFILE_FIELDS) + 1
    filled_count = total_count - len(missing_fields)

    percentage = round(
        filled_count / total_count * 100
    )

    optional_fields = []

    if profile.preferred_name is None:
        optional_fields.append("Предпочитаемое имя")

    if profile.target_weight_kg is None:
        optional_fields.append("Желаемый вес")

    return {
        "percentage": percentage,
        "is_complete": percentage == 100,
        "missing_fields": missing_fields,
        "optional_fields": optional_fields,
        "filled_count": filled_count,
        "total_count": total_count,
    }

async def get_profile_warnings(
    session: AsyncSession,
    user_id: int
) -> list[str]:

    profile = await get_user_profile(
        session,
        user_id
    )

    goals = await get_user_goals(
        session,
        user_id
    )

    if profile is None:
        return []

    warnings = []

    primary_goal = next(
        (
            goal.goal_type
            for goal in goals
            if goal.priority == GoalPriority.PRIMARY
        ),
        None
    )

    current_weight = profile.current_weight_kg
    target_weight = profile.target_weight_kg

    if current_weight is not None and target_weight is not None:
        if (
            primary_goal == FitnessGoalType.WEIGHT_LOSS
            and target_weight >= current_weight
        ):
            warnings.append(
                "Цель похудения указана, но желаемый вес "
                "не меньше текущего. Проверь целевой вес "
                "или выбранную цель."
            )

        if (
            primary_goal == FitnessGoalType.MUSCLE_GAIN
            and target_weight <= current_weight
        ):
            warnings.append(
                "Цель набора мышечной массы указана, "
                "но желаемый вес не больше текущего. "
                "Проверь целевой вес или выбранную цель."
            )

    if (
        profile.workouts_per_week
        and profile.preferred_training_days
        and len(profile.preferred_training_days)
        < profile.workouts_per_week
    ):
        warnings.append(
            "В расписании выбрано меньше предпочтительных "
            "дней, чем тренировок в неделю. Возможно, "
            "тебе стоит проверить расписание."
        )

    return warnings

async def get_body_measurements(
    session: AsyncSession,
    user_id: int,
    limit: int = 20
) -> list[BodyMeasurement]:

    result = await session.execute(
        select(BodyMeasurement)
        .where(BodyMeasurement.user_id == user_id)
        .order_by(
            desc(BodyMeasurement.measured_at),
            desc(BodyMeasurement.id)
        )
        .limit(limit)
    )

    return list(result.scalars().all())

async def add_body_measurement(
    session: AsyncSession,
    user_id: int,
    values: dict[str, Any],
    note: str | None = None
) -> BodyMeasurement:

    allowed_fields = {
        "weight_kg",
        "height_cm",
        "waist_cm",
        "chest_cm",
        "hips_cm",
        "body_fat_percentage",
    }

    unknown_fields = set(values) - allowed_fields

    if unknown_fields:
        raise ValueError(
            "Неизвестные параметры измерения: "
            + ", ".join(sorted(unknown_fields))
        )

    limits = {
        "weight_kg": ("20", "400"),
        "height_cm": ("80", "250"),
        "waist_cm": ("20", "250"),
        "chest_cm": ("20", "250"),
        "hips_cm": ("20", "250"),
        "body_fat_percentage": ("2", "70"),
    }

    normalized = {}

    for field, value in values.items():
        if value is None:
            normalized[field] = None
            continue

        try:
            number = Decimal(str(value).replace(",", "."))
        except (InvalidOperation, ValueError) as exc:
            raise ValueError(
                f"Параметр {field} должен быть числом."
            ) from exc

        if not number.is_finite():
            raise ValueError(
                f"Параметр {field} должен быть конечным числом."
            )

        minimum, maximum = map(Decimal, limits[field])

        if not minimum <= number <= maximum:
            raise ValueError(
                f"Параметр {field}: допустимый диапазон "
                f"от {minimum} до {maximum}."
            )

        normalized[field] = number

    if not any(value is not None for value in normalized.values()):
        raise ValueError(
            "Необходимо указать хотя бы один параметр."
        )

    if note is not None:
        note = note.strip() or None

        if note and len(note) > 500:
            raise ValueError(
                "Комментарий не должен превышать 500 символов."
            )

    profile = await get_or_create_user_profile(
        session,
        user_id
    )

    measurement = BodyMeasurement(
        user_id=user_id,
        **normalized,
        note=note,
        source="MANUAL"
    )

    session.add(measurement)

    # Актуальные основные параметры тоже обновляем.
    if normalized.get("weight_kg") is not None:
        profile.current_weight_kg = normalized["weight_kg"]

    if normalized.get("height_cm") is not None:
        profile.height_cm = normalized["height_cm"]

    try:
        await session.commit()
        await session.refresh(measurement)

    except Exception:
        await session.rollback()
        raise

    return measurement

async def delete_body_measurement(
    session: AsyncSession,
    user_id: int,
    measurement_id: int
) -> bool:

    result = await session.execute(
        select(BodyMeasurement).where(
            BodyMeasurement.id == measurement_id,
            BodyMeasurement.user_id == user_id
        )
    )

    measurement = result.scalar_one_or_none()

    if measurement is None:
        return False

    await session.delete(measurement)
    await session.commit()

async def update_profile_photo(
    session: AsyncSession,
    user_id: int,
    photo_file_id: str | None
) -> UserProfile:

    profile = await get_or_create_user_profile(
        session,
        user_id
    )

    profile.photo_file_id = photo_file_id

    await session.commit()
    await session.refresh(profile)

    return profile

async def delete_profile_only(
    session: AsyncSession,
    user_id: int
) -> None:

    await session.execute(
        delete(BodyMeasurement).where(
            BodyMeasurement.user_id == user_id
        )
    )

    await session.execute(
        delete(UserGoal).where(
            UserGoal.user_id == user_id
        )
    )

    await session.execute(
        delete(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    await session.commit()

async def delete_all_user_personal_data(
    session: AsyncSession,
    user_id: int
) -> None:

    # Сначала ответы, затем прохождения анкет.
    submission_ids = (
        select(QuestionnaireSubmission.id)
        .where(QuestionnaireSubmission.user_id == user_id)
    )

    await session.execute(
        delete(UserAnswer).where(
            UserAnswer.submission_id.in_(submission_ids)
        )
    )

    await session.execute(
        delete(QuestionnaireSubmission).where(
            QuestionnaireSubmission.user_id == user_id
        )
    )

    await session.execute(
        delete(BodyMeasurement).where(
            BodyMeasurement.user_id == user_id
        )
    )

    await session.execute(
        delete(UserGoal).where(
            UserGoal.user_id == user_id
        )
    )

    await session.execute(
        delete(UserProfile).where(
            UserProfile.user_id == user_id
        )
    )

    await session.commit()