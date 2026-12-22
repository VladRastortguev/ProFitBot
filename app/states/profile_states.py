from aiogram.fsm.state import State, StatesGroup


class ProfileSetup(StatesGroup):
    preferred_name = State()

    age = State()
    height_cm = State()
    current_weight_kg = State()
    target_weight_kg = State()

    primary_goal = State()
    secondary_goals = State()

    experience_level = State()
    training_location = State()

    workouts_per_week = State()
    session_duration_minutes = State()

    preferred_training_days = State()
    equipment = State()

class ProfileEdit(StatesGroup):
    # Личные данные
    preferred_name = State()
    age = State()
    height_cm = State()
    current_weight_kg = State()
    target_weight_kg = State()

    # Цели
    primary_goal = State()
    secondary_goals = State()

    # Параметры тренировок
    experience_level = State()
    training_location = State()
    workouts_per_week = State()
    session_duration_minutes = State()

    # Расписание и оборудование
    preferred_training_days = State()
    equipment = State()

class ProfilePhoto(StatesGroup):
    waiting = State()

class BodyMeasurementForm(StatesGroup):
    weight_kg = State()
    height_cm = State()
    waist_cm = State()
    chest_cm = State()
    hips_cm = State()
    body_fat_percentage = State()
    note = State()