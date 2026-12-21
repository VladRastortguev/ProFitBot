from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import (
    Question,
    QuestionnaireSubmission,
    UserAnswer,
    SubmissionStatus
)

from app.services.question_service import get_active_questions

async def get_active_submission(
    session: AsyncSession,
    user_id: int
):

    result = await session.execute(
        select(QuestionnaireSubmission)
        .where(
            QuestionnaireSubmission.user_id == user_id,
            QuestionnaireSubmission.status == SubmissionStatus.IN_PROGRESS
        )
        .order_by(QuestionnaireSubmission.id.desc())
        .limit(1)
    )

    return result.scalar_one_or_none()

async def start_submission(
    session: AsyncSession,
    user_id: int
):

    # Если пользователь уже начал анкету,
    # продолжаем существующее заполнение.
    existing = await get_active_submission(session, user_id)

    if existing:
        return existing

    questions = await get_active_questions(session)

    if not questions:
        return None

    submission = QuestionnaireSubmission(
        user_id=user_id,
        status=SubmissionStatus.IN_PROGRESS,
        question_ids=[question.id for question in questions],
        current_index=0
    )

    session.add(submission)

    await session.commit()
    await session.refresh(submission)

    return submission

async def get_current_question(
    session: AsyncSession,
    submission: QuestionnaireSubmission
):

    if submission.current_index >= len(submission.question_ids):
        return None

    question_id = submission.question_ids[
        submission.current_index
    ]

    return await session.get(Question, question_id)

async def save_answer(
    session: AsyncSession,
    submission: QuestionnaireSubmission,
    question: Question,
    answer: str
):

    if submission.current_index >= len(submission.question_ids):
        return False

    expected_id = submission.question_ids[
        submission.current_index
    ]

    if expected_id != question.id:
        return False

    user_answer = UserAnswer(
        submission_id=submission.id,
        question_id=question.id,
        answer=answer
    )

    session.add(user_answer)

    submission.current_index += 1

    if submission.current_index >= len(submission.question_ids):

        submission.status = SubmissionStatus.COMPLETED

        submission.completed_at = datetime.now(timezone.utc)

    await session.commit()

    return True