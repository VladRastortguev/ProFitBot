from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from app.keyboards.profile_setup import (
    GOALS,
    EXPERIENCE_OPTIONS,
    LOCATION_OPTIONS,
    DAYS,
    EQUIPMENT,
)

def profile_edit_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Личные данные",
                    callback_data="profile:edit:personal"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🎯 Цели",
                    callback_data="profile:edit:goals"
                )
            ],
            [
                InlineKeyboardButton(
                    text="🏋️ Параметры тренировок",
                    callback_data="profile:edit:training"
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 Расписание",
                    callback_data="profile:edit:schedule"
                )
            ],
            [
                InlineKeyboardButton(
                    text="💪 Оборудование",
                    callback_data="profile:edit:equipment"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад к профилю",
                    callback_data="profile:open"
                )
            ],
        ]
    )

def edit_input_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Пропустить",
                    callback_data="profile_edit:skip"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Очистить значение",
                    callback_data="profile_edit:clear"
                )
            ],
            [
                InlineKeyboardButton(
                    text="Отменить",
                    callback_data="profile_edit:cancel"
                )
            ],
        ]
    )

def edit_single_choice_keyboard(prefix, options, selected=None):
    buttons = []

    for value, label in options.items():
        mark = "✅ " if value == selected else ""

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile_edit:{prefix}:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Пропустить",
                callback_data="profile_edit:skip"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить",
                callback_data="profile_edit:cancel"
            )
        ],
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def edit_multi_choice_keyboard(
    prefix,
    options,
    selected=None
):
    selected = set(selected or [])
    buttons = []

    for value, label in options.items():
        mark = "✅ " if value in selected else "▫️ "

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile_edit:{prefix}:toggle:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Готово",
                callback_data=f"profile_edit:{prefix}:done"
            )
        ],
        [
            InlineKeyboardButton(
                text="Очистить выбор",
                callback_data=f"profile_edit:{prefix}:clear"
            )
        ],
        [
            InlineKeyboardButton(
                text="Пропустить",
                callback_data="profile_edit:skip"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить",
                callback_data="profile_edit:cancel"
            )
        ],
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def edit_primary_goal_keyboard(selected=None):
    buttons = []

    for value, label in GOALS.items():
        mark = "✅ " if value == selected else ""

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile_edit:primary:{value}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="Отменить",
            callback_data="profile_edit:cancel"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

def edit_secondary_goals_keyboard(selected=None):
    selected = set(selected or [])
    buttons = []

    for value, label in GOALS.items():
        mark = "✅ " if value in selected else "▫️ "

        buttons.append([
            InlineKeyboardButton(
                text=mark + label,
                callback_data=f"profile_edit:secondary:toggle:{value}"
            )
        ])

    buttons.extend([
        [
            InlineKeyboardButton(
                text="Готово",
                callback_data="profile_edit:secondary:done"
            )
        ],
        [
            InlineKeyboardButton(
                text="Убрать все второстепенные цели",
                callback_data="profile_edit:secondary:clear"
            )
        ],
        [
            InlineKeyboardButton(
                text="Отменить",
                callback_data="profile_edit:cancel"
            )
        ],
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)
