from aiogram.fsm.state import State, StatesGroup

class CreateQuestionStates(StatesGroup):

    waiting_for_text = State()
    waiting_for_type = State()
    waiting_for_options = State()