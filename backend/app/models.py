"""Persistent player state. Content is never stored here: rows reference content ids only,
so the curriculum can grow or be corrected without migrating saves."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Profile(Base):
    """One save slot."""

    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(60))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    last_played_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    rank_tier: Mapped[int] = mapped_column(Integer, default=1)
    seconds_played: Mapped[int] = mapped_column(Integer, default=0)
    world_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    world_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    clock_offset_days: Mapped[float] = mapped_column(Float, default=0.0)  # debug time travel
    settings: Mapped[dict] = mapped_column(JSON, default=dict)
    flags: Mapped[dict] = mapped_column(JSON, default=dict)  # one-off story beats already seen

    lessons: Mapped[list["LessonProgress"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    challenges: Mapped[list["ChallengeProgress"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    concepts: Mapped[list["ConceptMastery"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    attempts: Mapped[list["Attempt"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    capabilities: Mapped[list["CapabilityUnlock"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    events: Mapped[list["Event"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    ml_experiments: Mapped[list["MLExperiment"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    ml_model_cards: Mapped[list["MLModelCard"]] = relationship(back_populates="profile", cascade="all, delete-orphan")
    ai_traces: Mapped[list["AITrace"]] = relationship(cascade="all, delete-orphan")
    ai_evaluations: Mapped[list["AIEvaluation"]] = relationship(cascade="all, delete-orphan")


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    __table_args__ = (UniqueConstraint("profile_id", "lesson_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    lesson_id: Mapped[str] = mapped_column(String(40))
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    mastered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    stages_done: Mapped[dict] = mapped_column(JSON, default=dict)  # stage id -> ISO timestamp
    answers: Mapped[dict] = mapped_column(JSON, default=dict)  # question id -> {correct, tries}
    experiments: Mapped[list] = mapped_column(JSON, default=list)  # experiment ids detected
    explore_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    explore_skipped: Mapped[bool] = mapped_column(Boolean, default=False)
    seconds_spent: Mapped[int] = mapped_column(Integer, default=0)

    profile: Mapped[Profile] = relationship(back_populates="lessons")


class ChallengeProgress(Base):
    __tablename__ = "challenge_progress"
    __table_args__ = (UniqueConstraint("profile_id", "challenge_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    challenge_id: Mapped[str] = mapped_column(String(60))
    submissions: Mapped[int] = mapped_column(Integer, default=0)
    failed_submissions: Mapped[int] = mapped_column(Integer, default=0)
    runs: Mapped[int] = mapped_column(Integer, default=0)
    hints_revealed: Mapped[int] = mapped_column(Integer, default=0)  # highest hint level seen
    solution_revealed: Mapped[bool] = mapped_column(Boolean, default=False)
    passed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submissions_to_pass: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hints_at_pass: Mapped[int | None] = mapped_column(Integer, nullable=True)
    best_score: Mapped[float] = mapped_column(Float, default=0.0)
    xp_awarded: Mapped[int] = mapped_column(Integer, default=0)
    draft: Mapped[str | None] = mapped_column(Text, nullable=True)
    passed_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    understanding: Mapped[dict] = mapped_column(JSON, default=dict)  # question id -> {correct, tries}
    understanding_done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    seconds_spent: Mapped[int] = mapped_column(Integer, default=0)

    profile: Mapped[Profile] = relationship(back_populates="challenges")


class Attempt(Base):
    """Every submission, kept so that the player (and the weak-concept detector) can look back."""

    __tablename__ = "attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    challenge_id: Mapped[str] = mapped_column(String(60), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    code: Mapped[str] = mapped_column(Text)
    passed: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(20), default="ok")
    error_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    results: Mapped[dict] = mapped_column(JSON, default=dict)  # per-check outcomes and category scores
    duration_ms: Mapped[float] = mapped_column(Float, default=0.0)

    profile: Mapped[Profile] = relationship(back_populates="attempts")


class ConceptMastery(Base):
    """Evidence about one concept for one player, and its spaced-repetition schedule."""

    __tablename__ = "concept_mastery"
    __table_args__ = (UniqueConstraint("profile_id", "concept_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    concept_id: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(20), default="introduced")  # introduced | practised | mastered
    weak: Mapped[bool] = mapped_column(Boolean, default=False)
    weak_reason: Mapped[str | None] = mapped_column(String(120), nullable=True)
    passes: Mapped[int] = mapped_column(Integer, default=0)  # checks tagged with the concept that passed
    fails: Mapped[int] = mapped_column(Integer, default=0)  # submissions where a tagged check failed
    max_hint_level: Mapped[int] = mapped_column(Integer, default=0)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    mastered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    # spaced repetition
    interval_index: Mapped[int] = mapped_column(Integer, default=0)
    due_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reviews_passed: Mapped[int] = mapped_column(Integer, default=0)
    reviews_failed: Mapped[int] = mapped_column(Integer, default=0)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_drill_id: Mapped[str | None] = mapped_column(String(60), nullable=True)

    profile: Mapped[Profile] = relationship(back_populates="concepts")


class CapabilityUnlock(Base):
    """A firm capability the player has built. The office changes to show it."""

    __tablename__ = "capability_unlocks"
    __table_args__ = (UniqueConstraint("profile_id", "capability_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    capability_id: Mapped[str] = mapped_column(String(60))
    lesson_id: Mapped[str] = mapped_column(String(40))
    unlocked_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    profile: Mapped[Profile] = relationship(back_populates="capabilities")


class Event(Base):
    """Append-only activity log: XP awards, masteries, reviews, promotions."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    kind: Mapped[str] = mapped_column(String(40))
    ref: Mapped[str | None] = mapped_column(String(80), nullable=True)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    detail: Mapped[dict] = mapped_column(JSON, default=dict)

    profile: Mapped[Profile] = relationship(back_populates="events")


class MLExperiment(Base):
    """A persistent ML run: parameters, metrics, seed and optional lesson context."""

    __tablename__ = "ml_experiments"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    challenge_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    parameters: Mapped[dict] = mapped_column(JSON, default=dict)
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tags: Mapped[list] = mapped_column(JSON, default=list)
    baseline_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    baseline_metric: Mapped[float | None] = mapped_column(Float, nullable=True)
    validation: Mapped[str | None] = mapped_column(String(240), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    profile: Mapped[Profile] = relationship(back_populates="ml_experiments")


class MLModelCard(Base):
    """A persistent, evidence-bounded model card linked to a save."""

    __tablename__ = "ml_model_cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    challenge_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    intended_use: Mapped[str] = mapped_column(Text)
    limitations: Mapped[str] = mapped_column(Text)
    validation: Mapped[str] = mapped_column(Text)
    baseline: Mapped[str] = mapped_column(String(240))
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    seed: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    profile: Mapped[Profile] = relationship(back_populates="ml_model_cards")


class AITrace(Base):
    """A persisted AI gateway or agent trace attached to a save."""

    __tablename__ = "ai_traces"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    challenge_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    model: Mapped[str] = mapped_column(String(120), default="recorded")
    prompt: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    usage: Mapped[dict] = mapped_column(JSON, default=dict)
    trace: Mapped[list] = mapped_column(JSON, default=list)
    guardrails: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class AIEvaluation(Base):
    """A persisted retrieval or rubric evaluation attached to a save."""

    __tablename__ = "ai_evaluations"

    id: Mapped[int] = mapped_column(primary_key=True)
    profile_id: Mapped[int] = mapped_column(ForeignKey("profiles.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    challenge_id: Mapped[str | None] = mapped_column(String(60), nullable=True)
    kind: Mapped[str] = mapped_column(String(40))
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    details: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
