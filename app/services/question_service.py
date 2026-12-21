from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Question, QuestionType

async def create_question(
    session: AsyncSession,
    text: str,
    question_type: QuestionType,
    created_by: int,
    options: list[str] | None = None
):

    max_position = await session.scalar(
        select(func.max(Question.position))
    )

    question = Question(
        text=text,
        question_type=question_type,
        options=options,
        position=(max_position or 0) + 1,
        created_by=created_by
    )

    session.add(question)

    await session.commit()
    await session.refresh(question)

    return question

async def get_active_questions(session: AsyncSession):
    result = await session.execute(
        select(Question)
        .where(Question.is_active.is_(True))
        .order_by(Question.position, Question.id)
    )

    return list(result.scalars().all())

async def get_all_questions(session: AsyncSession):
    result = await session.execute(
        select(Question)
        .order_by(Question.position, Question.id)
    )

    return list(result.scalars().all())

async def deactivate_question(session: AsyncSession, question_id: int):
    question = await session.get(Question, question_id)

    if question is None:
        return False

    question.is_active = False

    await session.commit()

    return True