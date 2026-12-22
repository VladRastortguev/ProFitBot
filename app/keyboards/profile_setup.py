from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

GOALS = {
    "WEIGHT_LOSS": "Похудение",
    "MUSCLE_GAIN": "Набор мышечной массы",
    "MAINTENANCE": "Поддержание формы",
    "STRENGTH": "Развитие силы",
    "ENDURANCE": "Развитие выносливости",
    "GENERAL_FITNESS": "Общая физическая подготовка",
    "FLEXIBILITY": "Гибкость и мобильность",
}

EXPERIENCE_OPTIONS = {
    "BEGINNER": "Начинающий",
    "INTERMEDIATE": "Средний",
    "ADVANCED": "Продвинутый",
}

LOCATION_OPTIONS = {
    "HOME": "Дома",
    "GYM": "В тренажёрном зале",
    "OUTDOORS": "На улице",
    "MIXED": "В разных местах",
}

DAYS = {
    "mon": "Понедельник",
    "tue": "Вторник",
    "wed": "Среда",
    "thu": "Четверг",
    "fri": "Пятница",
    "sat": "Суббота",
    "sun": "Воскресенье",
}

EQUIPMENT = {
    "bodyweight": "Собственный вес",
    "dumbbells": "Гантели",
    "barbell": "Штанга",
    "resistance_bands": "Резиновые ленты",
    "machines": "Тренажёры",
    "kettlebell": "Гири",
    "pull_up_bar": "Турник",
}

def input_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data="profile:skip"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отменить заполнение",
                    callback_data="profile:cancel"
                )
            ]
        ]
    )

def primary_goal_keyboard(selected=None):
    buttons = []

    for value, label in GOALS.items():
        prefix = "✅ " if value == selected else ""

        buttons.append([
            InlineKeyboardButton(
                text=prefix + label,
                callback_data=f"profile:primary:{value}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="Отменить заполнение",
            callback_data="profile:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def secondary_goals_keyboard(selected=None):
    selected = set(selected or [])
    buttons = []

    for value, label in GOALS.items():
        prefix = "✅ " if value in selected else "▫️ "

        buttons.append([
            InlineKeyboardButton(
                text=prefix + label,
                callback_data=f"profile:secondary:toggle:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Готово",
                callback_data="profile:secondary:done"
            )
        ],
        [
            InlineKeyboardButton(
                text="Убрать все второстепенные цели",
                callback_data="profile:secondary:clear"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить заполнение",
                callback_data="profile:cancel"
            )
        ]
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def single_choice_keyboard(
    prefix: str,
    options: dict,
    selected=None
):
    buttons = []

    for value, label in options.items():
        mark = "✅ " if value == selected else ""

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile:{prefix}:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Пропустить",
                callback_data="profile:skip"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить заполнение",
                callback_data="profile:cancel"
            )
        ]
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def multi_choice_keyboard(
    prefix: str,
    options: dict,
    selected=None
):
    selected = set(selected or [])
    buttons = []

    for value, label in options.items():
        mark = "✅ " if value in selected else "▫️ "

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile:{prefix}:toggle:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Готово",
                callback_data=f"profile:{prefix}:done"
            )
        ],
        [
            InlineKeyboardButton(
                text="Очистить выбор",
                callback_data=f"profile:{prefix}:clear"
            )
        ],
        [
            InlineKeyboardButton(
                text="Пропустить",
                callback_data="profile:skip"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить заполнение",
                callback_data="profile:cancel"
            )
        ]
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)