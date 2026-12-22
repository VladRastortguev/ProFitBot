from datetime import datetime, timezone
from enum import Enum
from decimal import Decimal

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
    CheckConstraint,
    Index,
    Numeric,
    text,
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

class TrainingExperience(str, Enum):
    BEGINNER = "BEGINNER"
    INTERMEDIATE = "INTERMEDIATE"
    ADVANCED = "ADVANCED"

class TrainingLocation(str, Enum):
    HOME = "HOME"
    GYM = "GYM"
    OUTDOORS = "OUTDOORS"
    MIXED = "MIXED"

class FitnessGoalType(str, Enum):
    WEIGHT_LOSS = "WEIGHT_LOSS"
    MUSCLE_GAIN = "MUSCLE_GAIN"
    MAINTENANCE = "MAINTENANCE"
    STRENGTH = "STRENGTH"
    ENDURANCE = "ENDURANCE"
    GENERAL_FITNESS = "GENERAL_FITNESS"
    FLEXIBILITY = "FLEXIBILITY"

class GoalPriority(str, Enum):
    PRIMARY = "PRIMARY"
    SECONDARY = "SECONDARY"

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

    profile: Mapped["UserProfile | None"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan"
    )

    goals: Mapped[list["UserGoal"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )

    measurements: Mapped[list["BodyMeasurement"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )

class UserProfile(Base):
    __tablename__ = "user_profiles"

    __table_args__ = (
        CheckConstraint(
            "age IS NULL OR age BETWEEN 13 AND 100",
            name="ck_user_profile_age"
        ),
        CheckConstraint(
            "height_cm IS NULL OR height_cm BETWEEN 80 AND 250",
            name="ck_user_profile_height"
        ),
        CheckConstraint(
            "current_weight_kg IS NULL OR current_weight_kg BETWEEN 20 AND 400",
            name="ck_user_profile_current_weight"
        ),
        CheckConstraint(
            "target_weight_kg IS NULL OR target_weight_kg BETWEEN 20 AND 400",
            name="ck_user_profile_target_weight"
        ),
        CheckConstraint(
            "workouts_per_week IS NULL OR workouts_per_week BETWEEN 1 AND 7",
            name="ck_user_profile_workouts_per_week"
        ),
        CheckConstraint(
            "session_duration_minutes IS NULL OR session_duration_minutes BETWEEN 15 AND 240",
            name="ck_user_profile_session_duration"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    preferred_name: Mapped[str | None] = mapped_column(
        String(80),
        nullable=True
    )

    age: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    height_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    current_weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    target_weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    experience_level: Mapped[TrainingExperience | None] = mapped_column(
        SAEnum(TrainingExperience, name="training_experience"),
        nullable=True
    )

    training_location: Mapped[TrainingLocation | None] = mapped_column(
        SAEnum(TrainingLocation, name="training_location"),
        nullable=True
    )

    workouts_per_week: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    session_duration_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    preferred_training_days: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    equipment: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="profile"
    )

    photo_file_id: Mapped[str | None] = mapped_column(
        String(512),
        nullable=True
    )

class UserGoal(Base):
    __tablename__ = "user_goals"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "goal_type",
            name="uq_user_goal_type"
        ),
        Index(
            "uq_user_primary_goal",
            "user_id",
            unique=True,
            postgresql_where=text("priority = 'PRIMARY'"),
            sqlite_where=text("priority = 'PRIMARY'")
        )
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    goal_type: Mapped[FitnessGoalType] = mapped_column(
        SAEnum(FitnessGoalType, name="fitness_goal_type"),
        nullable=False
    )

    priority: Mapped[GoalPriority] = mapped_column(
        SAEnum(GoalPriority, name="goal_priority"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="goals"
    )

class BodyMeasurement(Base):
    __tablename__ = "body_measurements"

    __table_args__ = (
        CheckConstraint(
            "weight_kg IS NULL OR weight_kg BETWEEN 20 AND 400",
            name="ck_measurement_weight"
        ),
        CheckConstraint(
            "height_cm IS NULL OR height_cm BETWEEN 80 AND 250",
            name="ck_measurement_height"
        ),
        CheckConstraint(
            "waist_cm IS NULL OR waist_cm BETWEEN 20 AND 250",
            name="ck_measurement_waist"
        ),
        CheckConstraint(
            "chest_cm IS NULL OR chest_cm BETWEEN 20 AND 250",
            name="ck_measurement_chest"
        ),
        CheckConstraint(
            "hips_cm IS NULL OR hips_cm BETWEEN 20 AND 250",
            name="ck_measurement_hips"
        ),
        CheckConstraint(
            "body_fat_percentage IS NULL OR "
            "body_fat_percentage BETWEEN 2 AND 70",
            name="ck_measurement_body_fat"
        ),
        CheckConstraint(
            "weight_kg IS NOT NULL OR height_cm IS NOT NULL OR "
            "waist_cm IS NOT NULL OR chest_cm IS NOT NULL OR "
            "hips_cm IS NOT NULL OR body_fat_percentage IS NOT NULL",
            name="ck_measurement_has_value"
        ),
        Index(
            "ix_body_measurements_user_date",
            "user_id",
            "measured_at"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )

    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(6, 2),
        nullable=True
    )

    height_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    waist_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    chest_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    hips_cm: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    body_fat_percentage: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2),
        nullable=True
    )

    note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    source: Mapped[str] = mapped_column(
        String(20),
        default="MANUAL",
        nullable=False
    )

    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="measurements"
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