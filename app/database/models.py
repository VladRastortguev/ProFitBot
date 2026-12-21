from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    BigInteger,
    String,
    Text,
    DateTime,
    Boolean,
    Integer,
    ForeignKey,
    Enum as SAEnum,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
)

class Base(DeclarativeBase):
    pass

class UserRole(str, Enum):
    USER = "USER"
    ADMIN = "ADMIN"

class QuestionType(str, Enum):
    TEXT = "TEXT"
    NUMBER = "NUMBER"
    CHOICE = "CHOICE"

class SubmissionStatus(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    telegram_id: Mapped[int] = mapped_column(
        BigInteger,
        unique=True,
        index=True
    )

    username: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    first_name: Mapped[str] = mapped_column(
        String(255)
    )

    role: Mapped[UserRole] = mapped_column(
        SAEnum(UserRole),
        default=UserRole.USER,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column (
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    questions: Mapped[list["Question"]] = relationship(
        back_populates="creator"
    )

    submissions: Mapped[list["QuestionnaireSubmission"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )

class Question(Base):

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    text: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    question_type: Mapped[QuestionType] = mapped_column(
        SAEnum(QuestionType),
        nullable=False
    )

    options: Mapped[list[str] | None] = mapped_column(
        JSON,
        nullable=True
    )

    position: Mapped[int] = mapped_column(
        Integer,
        default=1,
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    creator: Mapped["User"] = relationship(
        back_populates="questions"
    )

class QuestionnaireSubmission(Base):

    __tablename__ = "questionnaire_submissions"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    status: Mapped[SubmissionStatus] = mapped_column(
        SAEnum(SubmissionStatus),
        default=SubmissionStatus.IN_PROGRESS,
        nullable=False
    )

    # Снимок списка вопросов на момент начала заполнения.
    question_ids: Mapped[list[int]] = mapped_column(
        JSON,
        nullable=False
    )

    current_index: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    user: Mapped["User"] = relationship(
        back_populates="submissions"
    )

    answers: Mapped[list["UserAnswer"]] = relationship(
        back_populates="submission",
        cascade="all, delete-orphan"
    )

class UserAnswer(Base):

    __tablename__ = "user_answers"

    __table_args__ = (
        UniqueConstraint(
            "submission_id",
            "question_id",
            name="uq_submission_question"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    submission_id: Mapped[int] = mapped_column(
        ForeignKey("questionnaire_submissions.id"),
        nullable=False,
        index=True
    )

    question_id: Mapped[int] = mapped_column(
        ForeignKey("questions.id"),
        nullable=False
    )

    answer: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    submission: Mapped["QuestionnaireSubmission"] = relationship(
        back_populates="answers"
    )