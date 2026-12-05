"""HTTP API. Thin by design: every rule lives in ``app.engine``."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import config
from app.api.payloads import challenge_payload, curriculum_payload, lesson_payload
from app.content.loader import ContentStore, get_store, reload_store
from app.content.models import Challenge, Lesson
from app.db import get_session
from app.engine import assessment
from app.engine.executor import Job, get_executor
from app.engine.progression import Game
from app.engine.ml_lab import JobRegistry
from app.engine import ai_lab
from app.models import (
    AITrace,
    AIEvaluation,
    Attempt,
    CapabilityUnlock,
    ChallengeProgress,
    ConceptMastery,
    Event,
    LessonProgress,
    MLExperiment,
    MLModelCard,
    Profile,
    utcnow,
)

router = APIRouter(prefix="/api")

SAVE_VERSION = 1
ML_JOB_REGISTRY = JobRegistry()


# ----------------------------------------------------------------------------- request bodies


class NewProfile(BaseModel):
    name: str = Field(min_length=1, max_length=60)


class CodeBody(BaseModel):
    code: str = Field(max_length=200_000)
    environment: str | None = None


class AnswerBody(BaseModel):
    question_id: str
    answer: Any


class WorldBody(BaseModel):
    x: float
    y: float


class FlagBody(BaseModel):
    key: str = Field(max_length=80)
    value: Any = True


class HeartbeatBody(BaseModel):
    seconds: int = Field(ge=0, le=600)
    lesson_id: str | None = None
    challenge_id: str | None = None


class AdvanceBody(BaseModel):
    days: float = Field(ge=0, le=400)


class ImportBody(BaseModel):
    save: dict


class MLExperimentBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    challenge_id: str | None = Field(default=None, max_length=60)
    parameters: dict[str, Any] = Field(default_factory=dict)
    metrics: dict[str, float] = Field(default_factory=dict)
    seed: int | None = Field(default=None, ge=0)
    tags: list[str] = Field(default_factory=list)
    baseline_name: str | None = Field(default=None, max_length=120)
    baseline_metric: float | None = None
    validation: str | None = Field(default=None, max_length=240)


class MLModelCardBody(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    challenge_id: str | None = Field(default=None, max_length=60)
    intended_use: str = Field(min_length=1)
    limitations: str = Field(min_length=1)
    validation: str = Field(min_length=1)
    baseline: str = Field(min_length=1, max_length=240)
    metrics: dict[str, float] = Field(default_factory=dict)
    seed: int | None = Field(default=None, ge=0)


class ModelGatewayBody(BaseModel):
    prompt: str = Field(min_length=1, max_length=40_000)
    model: str = Field(default="recorded", max_length=120)
    max_tokens: int = Field(default=256, ge=1, le=2048)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    token_budget: int = Field(default=4096, ge=1, le=100_000)
    name: str = Field(default="Recorded model call", max_length=120)
    challenge_id: str | None = Field(default=None, max_length=60)


class VectorSearchBody(BaseModel):
    query: str = Field(min_length=1, max_length=20_000)
    documents: list[dict] = Field(default_factory=list, max_length=10_000)
    top_k: int = Field(default=5, ge=1, le=100)


class RetrievalEvaluationBody(BaseModel):
    name: str = Field(default="Retrieval evaluation", max_length=120)
    challenge_id: str | None = Field(default=None, max_length=60)
    rankings: dict[str, list[str]]
    relevant_by_query: dict[str, list[str]]
    k: int = Field(default=5, ge=1, le=100)


class RubricBody(BaseModel):
    name: str = Field(default="Explanation rubric", max_length=120)
    challenge_id: str | None = Field(default=None, max_length=60)
    answer: str = Field(max_length=40_000)
    rubric: list[dict] = Field(default_factory=list, max_length=100)


# ----------------------------------------------------------------------------- helpers


def _profile(session: Session, profile_id: int) -> Profile:
    profile = session.get(Profile, profile_id)
    if profile is None:
        raise HTTPException(404, "No such save.")
    return profile


def _game(session: Session, profile_id: int) -> tuple[Game, ContentStore]:
    store = get_store()
    return Game(session, _profile(session, profile_id), store), store


def _lesson(store: ContentStore, lesson_id: str) -> Lesson:
    lesson = store.lessons.get(lesson_id)
    if lesson is None:
        raise HTTPException(404, f"Lesson {lesson_id} has no authored content yet.")
    return lesson


def _challenge(store: ContentStore, challenge_id: str) -> Challenge:
    challenge = store.challenges.get(challenge_id)
    if challenge is None:
        raise HTTPException(404, f"Unknown challenge {challenge_id}.")
    return challenge


def _require_open(game: Game, store: ContentStore, challenge: Challenge) -> None:
    """A challenge can be worked on only when its lesson stage is unlocked (or its review is due)."""
    if challenge.stage == "review":
        if not any(r["drill_id"] == challenge.id for r in game.due_reviews()):
            raise HTTPException(409, "This review is not due.")
        return
    lesson = store.lessons.get(challenge.lesson_id or "")
    if lesson is None or not game.stage_unlocked(lesson, challenge.stage):
        raise HTTPException(409, "This stage is still locked. Complete the earlier stages first.")


def _profile_summary(profile: Profile, store: ContentStore) -> dict:
    ranks = {r["tier"]: r["name"] for r in store.meta.get("ranks", [])}
    return {
        "id": profile.id,
        "name": profile.name,
        "xp": profile.xp or 0,
        "rank": ranks.get(profile.rank_tier or 1, "Apprentice"),
        "seconds_played": profile.seconds_played or 0,
        "lessons_mastered": sum(1 for l in profile.lessons if l.mastered_at),
        "created_at": profile.created_at.isoformat(),
        "last_played_at": profile.last_played_at.isoformat(),
    }


# ----------------------------------------------------------------------------- meta


@router.get("/health")
def health() -> dict:
    store = get_store()
    executor = get_executor()
    return {
        "ok": True,
        "sandbox": "seatbelt+rlimit+audit" if executor.seatbelt else "rlimit+audit",
        "libraries": config.SANDBOX_LIBRARIES,
        "content": {
            "modules": len(store.modules),
            "lessons_planned": len(store.lesson_refs),
            "lessons_authored": len(store.lessons),
            "challenges": len(store.challenges),
            "problems": store.problems,
        },
        "debug": config.DEBUG,
    }


@router.get("/curriculum")
def curriculum() -> dict:
    return curriculum_payload(get_store())


@router.post("/debug/reload-content")
def reload_content() -> dict:
    """Re-read content/ from disk without restarting the server. For authors, in debug mode only."""
    if not config.DEBUG:
        raise HTTPException(403, "Start the server with QUANTUM_DEBUG=1 to reload content.")
    store = reload_store()
    return {"lessons": len(store.lessons), "challenges": len(store.challenges), "problems": store.problems}


# ----------------------------------------------------------------------------- profiles (save slots)


@router.get("/profiles")
def list_profiles(session: Session = Depends(get_session)) -> list[dict]:
    store = get_store()
    profiles = session.scalars(select(Profile).order_by(Profile.last_played_at.desc())).all()
    return [_profile_summary(p, store) for p in profiles]


@router.post("/profiles")
def create_profile(body: NewProfile, session: Session = Depends(get_session)) -> dict:
    profile = Profile(name=body.name.strip(), xp=0, rank_tier=1, seconds_played=0, settings={}, flags={})
    session.add(profile)
    session.flush()
    return Game(session, profile, get_store()).state()


@router.delete("/profiles/{profile_id}")
def delete_profile(profile_id: int, session: Session = Depends(get_session)) -> dict:
    session.delete(_profile(session, profile_id))
    return {"deleted": profile_id}


@router.get("/profiles/{profile_id}/state")
def get_state(profile_id: int, session: Session = Depends(get_session)) -> dict:
    game, _ = _game(session, profile_id)
    game.profile.last_played_at = utcnow()
    return game.state()


@router.post("/profiles/{profile_id}/world")
def save_world(profile_id: int, body: WorldBody, session: Session = Depends(get_session)) -> dict:
    profile = _profile(session, profile_id)
    profile.world_x, profile.world_y = body.x, body.y
    return {"ok": True}


@router.post("/profiles/{profile_id}/flags")
def set_flag(profile_id: int, body: FlagBody, session: Session = Depends(get_session)) -> dict:
    game, _ = _game(session, profile_id)
    flags = dict(game.profile.flags or {})
    flags[body.key] = body.value
    game.profile.flags = flags
    return game.state()


@router.post("/profiles/{profile_id}/heartbeat")
def heartbeat(profile_id: int, body: HeartbeatBody, session: Session = Depends(get_session)) -> dict:
    game, _ = _game(session, profile_id)
    game.heartbeat(body.seconds, body.lesson_id, body.challenge_id)
    return {"seconds_played": game.profile.seconds_played}


@router.post("/profiles/{profile_id}/debug/advance")
def advance_clock(profile_id: int, body: AdvanceBody, session: Session = Depends(get_session)) -> dict:
    """Move this save's clock forward, to exercise spaced repetition without waiting days."""
    if not config.DEBUG:
        raise HTTPException(403, "Start the server with QUANTUM_DEBUG=1 to use time travel.")
    game, _ = _game(session, profile_id)
    game.profile.clock_offset_days = (game.profile.clock_offset_days or 0.0) + body.days
    return game.state()


# ----------------------------------------------------------------------------- ML laboratory


def _experiment_payload(row: MLExperiment) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "challenge_id": row.challenge_id,
        "parameters": row.parameters or {},
        "metrics": row.metrics or {},
        "seed": row.seed,
        "tags": row.tags or [],
        "baseline_name": row.baseline_name,
        "baseline_metric": row.baseline_metric,
        "validation": row.validation,
        "created_at": row.created_at.isoformat(),
    }


def _model_card_payload(row: MLModelCard) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "challenge_id": row.challenge_id,
        "intended_use": row.intended_use,
        "limitations": row.limitations,
        "validation": row.validation,
        "baseline": row.baseline,
        "metrics": row.metrics or {},
        "seed": row.seed,
        "created_at": row.created_at.isoformat(),
    }


@router.get("/profiles/{profile_id}/ml/experiments")
def list_ml_experiments(profile_id: int, session: Session = Depends(get_session)) -> list[dict]:
    _profile(session, profile_id)
    rows = session.scalars(
        select(MLExperiment).where(MLExperiment.profile_id == profile_id).order_by(MLExperiment.created_at.desc(), MLExperiment.id.desc())
    ).all()
    return [_experiment_payload(row) for row in rows]


@router.post("/profiles/{profile_id}/ml/experiments")
def record_ml_experiment(profile_id: int, body: MLExperimentBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    row = MLExperiment(
        profile_id=profile_id,
        name=body.name.strip(),
        challenge_id=body.challenge_id,
        parameters=body.parameters,
        metrics=body.metrics,
        seed=body.seed,
        tags=body.tags,
        baseline_name=body.baseline_name,
        baseline_metric=body.baseline_metric,
        validation=body.validation,
    )
    session.add(row)
    session.flush()
    return _experiment_payload(row)


@router.delete("/profiles/{profile_id}/ml/experiments/{experiment_id}")
def delete_ml_experiment(profile_id: int, experiment_id: int, session: Session = Depends(get_session)) -> dict:
    row = session.get(MLExperiment, experiment_id)
    if row is None or row.profile_id != profile_id:
        raise HTTPException(404, "No such experiment.")
    session.delete(row)
    return {"deleted": experiment_id}


@router.get("/profiles/{profile_id}/ml/model-cards")
def list_ml_model_cards(profile_id: int, session: Session = Depends(get_session)) -> list[dict]:
    _profile(session, profile_id)
    rows = session.scalars(
        select(MLModelCard).where(MLModelCard.profile_id == profile_id).order_by(MLModelCard.created_at.desc(), MLModelCard.id.desc())
    ).all()
    return [_model_card_payload(row) for row in rows]


@router.post("/profiles/{profile_id}/ml/model-cards")
def record_ml_model_card(profile_id: int, body: MLModelCardBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    row = MLModelCard(
        profile_id=profile_id,
        name=body.name.strip(),
        challenge_id=body.challenge_id,
        intended_use=body.intended_use.strip(),
        limitations=body.limitations.strip(),
        validation=body.validation.strip(),
        baseline=body.baseline.strip(),
        metrics=body.metrics,
        seed=body.seed,
    )
    session.add(row)
    session.flush()
    return _model_card_payload(row)


@router.delete("/profiles/{profile_id}/ml/model-cards/{card_id}")
def delete_ml_model_card(profile_id: int, card_id: int, session: Session = Depends(get_session)) -> dict:
    row = session.get(MLModelCard, card_id)
    if row is None or row.profile_id != profile_id:
        raise HTTPException(404, "No such model card.")
    session.delete(row)
    return {"deleted": card_id}


# ----------------------------------------------------------------------------- AI laboratory


def _ai_trace_payload(row: AITrace) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "challenge_id": row.challenge_id,
        "model": row.model,
        "prompt": row.prompt,
        "answer": row.answer,
        "usage": row.usage or {},
        "trace": row.trace or [],
        "guardrails": row.guardrails or {},
        "created_at": row.created_at.isoformat(),
    }


def _ai_evaluation_payload(row: AIEvaluation) -> dict:
    return {
        "id": row.id,
        "name": row.name,
        "challenge_id": row.challenge_id,
        "kind": row.kind,
        "metrics": row.metrics or {},
        "details": row.details or {},
        "created_at": row.created_at.isoformat(),
    }


@router.post("/profiles/{profile_id}/ai/gateway")
def call_ai_gateway(profile_id: int, body: ModelGatewayBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    guardrails = ai_lab.guardrail_check(body.prompt)
    result = ai_lab.gateway_call(
        body.prompt,
        model=body.model,
        max_tokens=body.max_tokens,
        temperature=body.temperature,
        token_budget=body.token_budget,
    )
    answer_guardrails = ai_lab.guardrail_check(result["answer"])
    combined_guardrails = {
        "prompt": guardrails,
        "answer": answer_guardrails,
    }
    row = AITrace(
        profile_id=profile_id,
        name=body.name,
        challenge_id=body.challenge_id,
        model=result["model"],
        prompt=body.prompt,
        answer=result["answer"],
        usage=result["usage"],
        trace=result["trace"],
        guardrails=combined_guardrails,
    )
    session.add(row)
    session.flush()
    return {**_ai_trace_payload(row), "cached": result["cached"], "budget": result["budget"], "fallback": result.get("fallback", False)}


@router.get("/profiles/{profile_id}/ai/traces")
def list_ai_traces(profile_id: int, session: Session = Depends(get_session)) -> list[dict]:
    _profile(session, profile_id)
    rows = session.scalars(
        select(AITrace).where(AITrace.profile_id == profile_id).order_by(AITrace.created_at.desc(), AITrace.id.desc())
    ).all()
    return [_ai_trace_payload(row) for row in rows]


@router.post("/profiles/{profile_id}/ai/vector-search")
def ai_vector_search(profile_id: int, body: VectorSearchBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    return {"results": ai_lab.vector_search(body.query, body.documents, body.top_k)}


@router.post("/profiles/{profile_id}/ai/evaluations/retrieval")
def evaluate_ai_retrieval(profile_id: int, body: RetrievalEvaluationBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    relevant = {query_id: set(doc_ids) for query_id, doc_ids in body.relevant_by_query.items()}
    metrics = ai_lab.evaluate_retrieval(body.rankings, relevant, body.k)
    row = AIEvaluation(
        profile_id=profile_id,
        name=body.name,
        challenge_id=body.challenge_id,
        kind="retrieval",
        metrics=metrics,
        details={"rankings": body.rankings, "relevant_by_query": body.relevant_by_query},
    )
    session.add(row)
    session.flush()
    return _ai_evaluation_payload(row)


@router.post("/profiles/{profile_id}/ai/evaluations/rubric")
def evaluate_ai_rubric(profile_id: int, body: RubricBody, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    result = ai_lab.grade_rubric(body.answer, body.rubric)
    row = AIEvaluation(
        profile_id=profile_id,
        name=body.name,
        challenge_id=body.challenge_id,
        kind="rubric",
        metrics={"passed": result["passed"], "score": result["score"]},
        details={"criteria": result["criteria"]},
    )
    session.add(row)
    session.flush()
    return _ai_evaluation_payload(row)


@router.get("/profiles/{profile_id}/ai/evaluations")
def list_ai_evaluations(profile_id: int, session: Session = Depends(get_session)) -> list[dict]:
    _profile(session, profile_id)
    rows = session.scalars(
        select(AIEvaluation).where(AIEvaluation.profile_id == profile_id).order_by(AIEvaluation.created_at.desc(), AIEvaluation.id.desc())
    ).all()
    return [_ai_evaluation_payload(row) for row in rows]


@router.post("/profiles/{profile_id}/ai/guardrails")
def check_ai_guardrails(profile_id: int, body: dict, session: Session = Depends(get_session)) -> dict:
    _profile(session, profile_id)
    text = str(body.get("text", ""))
    if len(text) > 40_000:
        raise HTTPException(422, "Text is too long.")
    return ai_lab.guardrail_check(text)


# ----------------------------------------------------------------------------- lessons


@router.get("/profiles/{profile_id}/lessons/{lesson_id}")
def get_lesson(profile_id: int, lesson_id: str, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if game.lesson_status(lesson_id) == "locked":
        raise HTTPException(409, "This lesson is locked until its prerequisites are mastered.")
    return lesson_payload(store, game, lesson)


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/accept")
def accept_ticket(profile_id: int, lesson_id: str, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if game.lesson_status(lesson_id) == "locked":
        raise HTTPException(409, "This lesson is locked until its prerequisites are mastered.")
    game.accept_ticket(lesson)
    return game.state()


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/answer")
def answer_concept_check(
    profile_id: int, lesson_id: str, body: AnswerBody, session: Session = Depends(get_session)
) -> dict:
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if not game.stage_unlocked(lesson, "understand"):
        raise HTTPException(409, "Collect this ticket first.")
    question = next((q for q in lesson.questions if q.id == body.question_id), None)
    if question is None:
        raise HTTPException(404, "Unknown question.")
    correct = assessment.grade_question(question, body.answer)
    row = game.lesson_row(lesson_id)
    row.answers = game.record_answer(row.answers or {}, question.id, correct)
    tries = row.answers[question.id]["tries"]
    if not correct and question.concept:
        concept = game.concept_row(question.concept)
        concept.fails = (concept.fails or 0) + 1
    if all((row.answers or {}).get(q.id, {}).get("correct") for q in lesson.questions):
        game.complete_stage(lesson, "understand")
    return {
        "correct": correct,
        "tries": tries,
        "explain": question.explain if (correct or tries >= 2) else None,
        "lesson": lesson_payload(store, game, lesson),
        "state": game.state(),
    }


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/understand/complete")
def complete_briefing(profile_id: int, lesson_id: str, session: Session = Depends(get_session)) -> dict:
    """Lessons without concept checks (boss briefings) complete Understand by being read."""
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if not game.stage_unlocked(lesson, "understand"):
        raise HTTPException(409, "Collect this ticket first.")
    if lesson.questions:
        raise HTTPException(409, "Answer the concept checks to complete this stage.")
    game.complete_stage(lesson, "understand")
    return {"lesson": lesson_payload(store, game, lesson), "state": game.state()}


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/explore/run")
def run_explore(profile_id: int, lesson_id: str, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if lesson.explore is None or not game.stage_unlocked(lesson, "explore"):
        raise HTTPException(409, "Explore is not open yet.")
    result = get_executor().run(assessment.explore_job(store, lesson.explore, body.code))
    row = game.lesson_row(lesson_id)
    row.explore_code = body.code
    found = list(row.experiments or [])
    newly = []
    for item in result.checks or []:
        if item["passed"] and item["id"] not in found:
            found.append(item["id"])
            newly.append(item["id"])
    row.experiments = found
    wanted = [e.id for e in lesson.explore.experiments]
    if wanted and all(e in found for e in wanted):
        game.complete_stage(lesson, "explore")
    return {
        "execution": assessment.execution_payload(result, body.code),
        "newly_detected": newly,
        "lesson": lesson_payload(store, game, lesson),
        "state": game.state(),
    }


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/explore/skip")
def skip_explore(profile_id: int, lesson_id: str, session: Session = Depends(get_session)) -> dict:
    """Experienced players may skip Explore. It pays no XP; nothing can skip Master."""
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if lesson.explore is None or not game.stage_unlocked(lesson, "explore"):
        raise HTTPException(409, "Explore is not open yet.")
    row = game.lesson_row(lesson_id)
    if not game.stage_done(lesson, "explore"):
        row.explore_skipped = True
        game.complete_stage(lesson, "explore")
    return {"lesson": lesson_payload(store, game, lesson), "state": game.state()}


@router.post("/profiles/{profile_id}/lessons/{lesson_id}/fast-track")
def fast_track(profile_id: int, lesson_id: str, session: Session = Depends(get_session)) -> dict:
    """Skip Explore, Implement and Apply (no XP) after a clean first pass at the concept checks."""
    game, store = _game(session, profile_id)
    lesson = _lesson(store, lesson_id)
    if not game.fast_track(lesson):
        raise HTTPException(409, game.fast_track_status(lesson)["reason"] or "Fast-track is not available for this lesson.")
    return {"lesson": lesson_payload(store, game, lesson), "state": game.state()}


@router.post("/profiles/{profile_id}/stages/{stage_id}/sign-off")
def sign_off_stage(profile_id: int, stage_id: int, session: Session = Depends(get_session)) -> dict:
    """The Managing Partner signs off a firm stage whose modules and capstones are all mastered."""
    game, _ = _game(session, profile_id)
    try:
        game.sign_off_stage(stage_id)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    return game.state()


# ----------------------------------------------------------------------------- challenges


@router.get("/profiles/{profile_id}/challenges/{challenge_id}")
def get_challenge(profile_id: int, challenge_id: str, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    return challenge_payload(store, game, _challenge(store, challenge_id))


@router.post("/profiles/{profile_id}/run")
def run_scratch(profile_id: int, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    """Run code with no assessment: the scratchpad."""
    _profile(session, profile_id)
    result = get_executor().run(Job(code=body.code))
    return {"execution": assessment.execution_payload(result, body.code)}


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/run")
def run_challenge(profile_id: int, challenge_id: str, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    """Run the player's code as-is (no checks), with the challenge's datasets and limits."""
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    _require_open(game, store, challenge)
    row = game.challenge_row(challenge_id)
    row.runs = (row.runs or 0) + 1
    row.draft = body.code
    try:
        job = assessment.job_for(
            store, challenge, body.code, with_checks=False, environment=body.environment
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    result = get_executor().run(job)
    return {"execution": assessment.execution_payload(result, body.code)}


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/jobs/run")
def start_challenge_job(profile_id: int, challenge_id: str, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    """Start a tracked Run job that can be polled and cancelled."""
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    _require_open(game, store, challenge)
    row = game.challenge_row(challenge_id)
    row.runs = (row.runs or 0) + 1
    row.draft = body.code

    def execute(cancel_event):
        try:
            job = assessment.job_for(store, challenge, body.code, with_checks=False, environment=body.environment)
        except ValueError as exc:
            raise exc
        job.cancel_event = cancel_event
        return get_executor().run(job)

    try:
        job = ML_JOB_REGISTRY.start(profile_id, f"run:{challenge_id}", execute)
    except RuntimeError as exc:
        raise HTTPException(429, str(exc)) from exc
    return ML_JOB_REGISTRY.payload(job)


@router.get("/profiles/{profile_id}/ml/jobs/{job_id}")
def get_ml_job(profile_id: int, job_id: str) -> dict:
    try:
        job = ML_JOB_REGISTRY.get(job_id, profile_id)
    except KeyError:
        raise HTTPException(404, "No such ML job.")
    return ML_JOB_REGISTRY.payload(job)


@router.delete("/profiles/{profile_id}/ml/jobs/{job_id}")
def cancel_ml_job(profile_id: int, job_id: str) -> dict:
    try:
        job = ML_JOB_REGISTRY.cancel(job_id, profile_id)
    except KeyError:
        raise HTTPException(404, "No such ML job.")
    return ML_JOB_REGISTRY.payload(job)


@router.put("/profiles/{profile_id}/challenges/{challenge_id}/draft")
def save_draft(profile_id: int, challenge_id: str, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    game.challenge_row(_challenge(store, challenge_id).id).draft = body.code
    return {"saved": True}


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/submit")
def submit(profile_id: int, challenge_id: str, body: CodeBody, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    _require_open(game, store, challenge)
    report = assessment.judge(store, get_executor(), challenge, body.code)
    if report["internal_error"]:
        # The assessment itself broke. That is our bug, never the player's failed attempt.
        raise HTTPException(500, "The assessment for this challenge failed to run. Your attempt was not counted.")
    execution = report["execution"]
    outcome = game.record_submission(
        challenge,
        body.code,
        passed=report["passed"],
        score=report["score"],
        status=execution["status"],
        error_type=(execution["error"] or {}).get("type"),
        results={"checks": report["checks"], "categories": report["categories"]},
        duration_ms=execution["duration_ms"],
    )
    del report["internal_error"]
    return {
        "report": report,
        "outcome": outcome,
        "challenge": challenge_payload(store, game, challenge),
        "state": game.state(),
    }


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/hint")
def hint(profile_id: int, challenge_id: str, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    _require_open(game, store, challenge)
    revealed = game.reveal_hint(challenge)
    if revealed is None:
        raise HTTPException(409, "No further hints are available for this challenge.")
    return {"level": revealed[0], "text": revealed[1], "challenge": challenge_payload(store, game, challenge)}


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/reveal")
def reveal(profile_id: int, challenge_id: str, session: Session = Depends(get_session)) -> dict:
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    solution = game.reveal_solution(challenge)
    if solution is None:
        raise HTTPException(409, game.can_reveal_solution(challenge)[1])
    return {"solution": solution, "challenge": challenge_payload(store, game, challenge)}


@router.post("/profiles/{profile_id}/challenges/{challenge_id}/answer")
def answer_understanding(
    profile_id: int, challenge_id: str, body: AnswerBody, session: Session = Depends(get_session)
) -> dict:
    game, store = _game(session, profile_id)
    challenge = _challenge(store, challenge_id)
    row = game.challenge_row(challenge_id)
    if not row.passed_at:
        raise HTTPException(409, "Pass the challenge first.")
    question = next((q for q in challenge.understanding if q.id == body.question_id), None)
    if question is None:
        raise HTTPException(404, "Unknown question.")
    correct = assessment.grade_question(question, body.answer)
    row.understanding = game.record_answer(row.understanding or {}, question.id, correct)
    tries = row.understanding[question.id]["tries"]
    stage_complete = game.finish_understanding(challenge)
    return {
        "correct": correct,
        "tries": tries,
        "explain": question.explain if (correct or tries >= 2) else None,
        "stage_complete": stage_complete,
        "challenge": challenge_payload(store, game, challenge),
        "state": game.state(),
    }


@router.get("/profiles/{profile_id}/challenges/{challenge_id}/attempts")
def attempts(profile_id: int, challenge_id: str, session: Session = Depends(get_session)) -> list[dict]:
    _profile(session, profile_id)
    rows = session.scalars(
        select(Attempt)
        .where(Attempt.profile_id == profile_id, Attempt.challenge_id == challenge_id)
        .order_by(Attempt.created_at.desc())
        .limit(30)
    ).all()
    return [
        {
            "id": a.id,
            "created_at": a.created_at.isoformat(),
            "passed": a.passed,
            "score": a.score,
            "status": a.status,
            "error_type": a.error_type,
            "code": a.code,
        }
        for a in rows
    ]


# ----------------------------------------------------------------------------- export / import


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _when(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None


def _columns(row, skip: tuple[str, ...] = ("id", "profile_id")) -> dict:
    out = {}
    for column in row.__table__.columns:
        if column.name in skip:
            continue
        value = getattr(row, column.name)
        out[column.name] = _iso(value) if isinstance(value, datetime) else value
    return out


def _restore(model, data: dict, profile_id: int):
    values = {}
    for column in model.__table__.columns:
        if column.name in ("id", "profile_id") or column.name not in data:
            continue
        value = data[column.name]
        if value is not None and column.type.python_type is datetime:
            value = _when(value)
        values[column.name] = value
    return model(profile_id=profile_id, **values)


@router.get("/profiles/{profile_id}/export")
def export_save(profile_id: int, session: Session = Depends(get_session)) -> dict:
    profile = _profile(session, profile_id)
    return {
        "format": "quantum-save",
        "version": SAVE_VERSION,
        "exported_at": utcnow().isoformat(),
        "profile": _columns(profile, skip=("id",)),
        "lessons": [_columns(r) for r in profile.lessons],
        "challenges": [_columns(r) for r in profile.challenges],
        "concepts": [_columns(r) for r in profile.concepts],
        "capabilities": [_columns(r) for r in profile.capabilities],
        "events": [_columns(r) for r in profile.events],
        "attempts": [_columns(r) for r in profile.attempts[-500:]],
        "ml_experiments": [_columns(r) for r in profile.ml_experiments],
        "ml_model_cards": [_columns(r) for r in profile.ml_model_cards],
        "ai_traces": [_columns(r) for r in profile.ai_traces],
        "ai_evaluations": [_columns(r) for r in profile.ai_evaluations],
    }


@router.post("/profiles/import")
def import_save(body: ImportBody, session: Session = Depends(get_session)) -> dict:
    save = body.save
    if save.get("format") != "quantum-save" or save.get("version", 0) > SAVE_VERSION:
        raise HTTPException(400, "This file is not a QUANTUM save this version can read.")
    try:
        data = dict(save["profile"])
        profile = Profile(
            **{
                c.name: (_when(data[c.name]) if c.type.python_type is datetime and data.get(c.name) else data.get(c.name))
                for c in Profile.__table__.columns
                if c.name != "id" and c.name in data
            }
        )
        session.add(profile)
        session.flush()
        for model, key in (
            (LessonProgress, "lessons"),
            (ChallengeProgress, "challenges"),
            (ConceptMastery, "concepts"),
            (CapabilityUnlock, "capabilities"),
            (Event, "events"),
            (Attempt, "attempts"),
            (MLExperiment, "ml_experiments"),
            (MLModelCard, "ml_model_cards"),
            (AITrace, "ai_traces"),
            (AIEvaluation, "ai_evaluations"),
        ):
            for item in save.get(key, []):
                session.add(_restore(model, item, profile.id))
        session.flush()
        session.refresh(profile)
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(400, f"The save file is damaged: {exc}") from exc
    return Game(session, profile, get_store()).state()
