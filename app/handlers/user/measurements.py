from decimal import Decimal, InvalidOperation

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.database.engine import async_session
from app.database.models import User

from app.states.profile_states import BodyMeasurementForm

from app.keyboards.measurements import (
    measurements_keyboard,
    measurement_delete_keyboard,
    measurement_delete_confirm_keyboard,
    measurement_input_keyboard,
)

from app.services.profile_service import (
    get_body_measurements,
    add_body_measurement,
    delete_body_measurement,
)


router = Router()

MEASUREMENT_FIELDS = [
    (
        "weight_kg",
        BodyMeasurementForm.weight_kg,
        "Укажи текущий вес в килограммах.",
        Decimal("20"),
        Decimal("400"),
        "кг"
    ),
    (
        "height_cm",
        BodyMeasurementForm.height_cm,
        "Укажи рост в сантиметрах.",
        Decimal("80"),
        Decimal("250"),
        "см"
    ),
    (
        "waist_cm",
        BodyMeasurementForm.waist_cm,
        "Укажи окружность талии в сантиметрах.",
        Decimal("20"),
        Decimal("250"),
        "см"
    ),
    (
        "chest_cm",
        BodyMeasurementForm.chest_cm,
        "Укажи окружность груди в сантиметрах.",
        Decimal("20"),
        Decimal("250"),
        "см"
    ),
    (
        "hips_cm",
        BodyMeasurementForm.hips_cm,
        "Укажи окружность бёдер в сантиметрах.",
        Decimal("20"),
        Decimal("250"),
        "см"
    ),
    (
        "body_fat_percentage",
        BodyMeasurementForm.body_fat_percentage,
        "Укажи процент жира в организме.",
        Decimal("2"),
        Decimal("70"),
        "%"
    ),
]

def format_value(value, suffix=""):
    if value is None:
        return "—"

    result = format(value, "f")

    if "." in result:
        result = result.rstrip("0").rstrip(".")

    return f"{result}{suffix}"

async def show_measurements(
    event,
    user_id: int
):
    async with async_session() as session:
        measurements = await get_body_measurements(
            session,
            user_id,
            limit=10
        )

    if not measurements:
        await event.answer(
            "📊 История измерений пока пуста.\n\n"
            "Добавь первое измерение, чтобы отслеживать "
            "изменения физических параметров.",
            reply_markup=measurements_keyboard()
        )
        return

    await event.answer(
        "📊 ИСТОРИЯ ИЗМЕРЕНИЙ\n\n"
        "Показываю последние 10 записей. "
        "Самые новые находятся выше."
    )

    for measurement in measurements:
        measured_at = measurement.measured_at

        if measured_at.tzinfo is None:
            date_text = measured_at.strftime("%d.%m.%Y %H:%M")
        else:
            date_text = measured_at.astimezone().strftime(
                "%d.%m.%Y %H:%M"
            )

        lines = [
            f"📅 {date_text}",
            f"Вес: {format_value(measurement.weight_kg, ' кг')}",
            f"Рост: {format_value(measurement.height_cm, ' см')}",
            f"Талия: {format_value(measurement.waist_cm, ' см')}",
            f"Грудь: {format_value(measurement.chest_cm, ' см')}",
            f"Бёдра: {format_value(measurement.hips_cm, ' см')}",
            (
                "Жир: "
                + format_value(
                    measurement.body_fat_percentage,
                    "%"
                )
            ),
        ]

        if measurement.note:
            lines.append(f"Комментарий: {measurement.note}")

        await event.answer(
            "\n".join(lines),
            reply_markup=measurement_delete_keyboard(
                measurement.id
            )
        )

    await event.answer(
        "Управление историей:",
        reply_markup=measurements_keyboard()
    )

@router.callback_query(
    F.data == "profile:measurements"
)
async def open_measurements(
    callback: CallbackQuery,
    db_user: User
):
    await show_measurements(
        callback.message,
        db_user.id
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("measurement:delete:")
)
async def ask_delete_measurement(
    callback: CallbackQuery
):
    measurement_id = int(
        callback.data.split(":")[-1]
    )

    await callback.message.answer(
        f"Удалить запись измерения №{measurement_id}?\n\n"
        "Это действие нельзя отменить.",
        reply_markup=measurement_delete_confirm_keyboard(
            measurement_id
        )
    )

    await callback.answer()

@router.callback_query(
    F.data.startswith("measurement:delete_confirm:")
)
async def confirm_delete_measurement(
    callback: CallbackQuery,
    db_user: User
):
    measurement_id = int(
        callback.data.split(":")[-1]
    )

    async with async_session() as session:
        deleted = await delete_body_measurement(
            session,
            db_user.id,
            measurement_id
        )

    if not deleted:
        await callback.answer(
            "Запись не найдена.",
            show_alert=True
        )
        return

    await callback.message.answer(
        "✅ Запись удалена."
    )

    await show_measurements(
        callback.message,
        db_user.id
    )

    await callback.answer()

@router.callback_query(
    F.data == "measurement:delete_cancel"
)
async def cancel_delete_measurement(
    callback: CallbackQuery
):
    await callback.message.answer(
        "Удаление отменено."
    )

    await callback.answer()

async def ask_measurement_field(
    event,
    state: FSMContext,
    index: int
):
    if index >= len(MEASUREMENT_FIELDS):
        await state.set_state(BodyMeasurementForm.note)

        await event.answer(
            "Можешь добавить комментарий к измерению "
            "(необязательно), например: «Утреннее измерение».\n\n"
            "Или нажми «Пропустить».",
            reply_markup=measurement_input_keyboard()
        )
        return

    field, state_value, question, minimum, maximum, suffix = (
        MEASUREMENT_FIELDS[index]
    )

    await state.set_state(state_value)

    await event.answer(
        f"{question}\n\n"
        f"Допустимый диапазон: {minimum}–{maximum} {suffix}.",
        reply_markup=measurement_input_keyboard()
    )

async def save_measurement_form(
    event,
    state: FSMContext,
    db_user: User,
    note: str | None = None
):
    data = await state.get_data()

    values = data.get("measurement_values", {})

    try:
        async with async_session() as session:
            await add_body_measurement(
                session,
                db_user.id,
                values,
                note
            )

    except ValueError as error:
        await event.answer(
            f"Не удалось сохранить измерение: {error}\n\n"
            "Укажи хотя бы один параметр."
        )

        await ask_measurement_field(
            event,
            state,
            0
        )
        return

    await state.clear()

    await event.answer(
        "✅ Измерение сохранено. "
        "Текущий вес и рост профиля обновлены, "
        "если они были указаны."
    )

    await show_measurements(
        event,
        db_user.id
    )

@router.callback_query(
    F.data == "measurement:add"
)
async def start_measurement_form(
    callback: CallbackQuery,
    state: FSMContext
):
    await state.clear()

    await state.update_data(
        measurement_values={}
    )

    await ask_measurement_field(
        callback.message,
        state,
        0
    )

    await callback.answer()

async def process_measurement_field(
    message: Message,
    state: FSMContext,
    index: int
):
    field, _, _, minimum, maximum, suffix = (
        MEASUREMENT_FIELDS[index]
    )

    try:
        value = Decimal(
            (message.text or "").strip().replace(",", ".")
        )

        if not value.is_finite():
            raise ValueError

    except (InvalidOperation, ValueError):
        await message.answer(
            "Введи числовое значение, например 82 или 74.5.",
            reply_markup=measurement_input_keyboard()
        )
        return

    if not minimum <= value <= maximum:
        await message.answer(
            f"Значение должно быть от {minimum} до "
            f"{maximum} {suffix}.",
            reply_markup=measurement_input_keyboard()
        )
        return

    data = await state.get_data()

    values = data.get("measurement_values", {})
    values[field] = value

    await state.update_data(
        measurement_values=values
    )

    await ask_measurement_field(
        message,
        state,
        index + 1
    )

@router.message(BodyMeasurementForm.weight_kg)
async def process_measurement_weight(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 0)

@router.message(BodyMeasurementForm.height_cm)
async def process_measurement_height(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 1)

@router.message(BodyMeasurementForm.waist_cm)
async def process_measurement_waist(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 2)

@router.message(BodyMeasurementForm.chest_cm)
async def process_measurement_chest(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 3)

@router.message(BodyMeasurementForm.hips_cm)
async def process_measurement_hips(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 4)

@router.message(BodyMeasurementForm.body_fat_percentage)
async def process_measurement_body_fat(
    message: Message,
    state: FSMContext
):
    await process_measurement_field(message, state, 5)

@router.message(BodyMeasurementForm.note)
async def process_measurement_note(
    message: Message,
    state: FSMContext,
    db_user: User
):
    note = (message.text or "").strip()

    if len(note) > 500:
        await message.answer(
            "Комментарий не должен превышать 500 символов."
        )
        return

    await save_measurement_form(
        message,
        state,
        db_user,
        note or None
    )

@router.callback_query(
    F.data == "measurement:skip"
)
async def skip_measurement_field(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    current_state = await state.get_state()

    if current_state == BodyMeasurementForm.note.state:
        await save_measurement_form(
            callback.message,
            state,
            db_user,
            None
        )

        await callback.answer()
        return

    field_index = next(
        (
            index
            for index, (_, state_value, *_)
            in enumerate(MEASUREMENT_FIELDS)
            if state_value.state == current_state
        ),
        None
    )

    if field_index is None:
        await callback.answer(
            "Неизвестный шаг.",
            show_alert=True
        )
        return

    await ask_measurement_field(
        callback.message,
        state,
        field_index + 1
    )

    await callback.answer()

@router.callback_query(
    F.data == "measurement:cancel"
)
async def cancel_measurement_form(
    callback: CallbackQuery,
    state: FSMContext,
    db_user: User
):
    await state.clear()

    await callback.message.answer(
        "Добавление измерения отменено."
    )

    await show_measurements(
        callback.message,
        db_user.id
    )

    await callback.answer()