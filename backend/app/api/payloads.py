"""Builds what the client is allowed to see. Solutions, hidden checks and answers never leave
the server until the player has earned them."""

from __future__ import annotations

import ast
from functools import lru_cache

from app.content.loader import ContentStore
from app.content.models import Challenge, Lesson, Question
from app.engine import market_environments
from app.engine.assessment import public_question
from app.engine.progression import Game


@lru_cache(maxsize=512)
def check_outline(source: str) -> tuple[dict, ...]:
    """The list of checks a file declares, read statically (nothing is executed)."""
    outline = []
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return ()
    for node in tree.body:
        if not isinstance(node, ast.FunctionDef):
            continue
        for decorator in node.decorator_list:
            if isinstance(decorator, ast.Call) and getattr(decorator.func, "id", None) == "check":
                keywords = {
                    k.arg: k.value.value for k in decorator.keywords if isinstance(k.value, ast.Constant) and k.arg
                }
                title = decorator.args[0].value if decorator.args and isinstance(decorator.args[0], ast.Constant) else node.name
                hidden = bool(keywords.get("hidden", False))
                outline.append(
                    {
                        "id": keywords.get("id", node.name),
                        "title": "Hidden check" if hidden else title,
                        "category": keywords.get("category", "correctness"),
                        "hidden": hidden,
                    }
                )
    return tuple(outline)


def _questions(questions: list[Question], answered: dict) -> list[dict]:
    out = []
    for question in questions:
        entry = public_question(question)
        record = (answered or {}).get(question.id) or {}
        entry["correct"] = bool(record.get("correct"))
        entry["tries"] = int(record.get("tries", 0))
        if entry["correct"]:
            entry["explain"] = question.explain
            entry["answer"] = question.answer
        out.append(entry)
    return out


def _concepts(store: ContentStore, game: Game, ids: list[str]) -> list[dict]:
    out = []
    for concept_id in ids:
        row = game._concepts.get(concept_id)
        out.append(
            {
                "id": concept_id,
                "name": store.concept_name(concept_id),
                "state": row.state if row else "new",
                "weak": bool(row.weak) if row else False,
            }
        )
    return out


def challenge_payload(store: ContentStore, game: Game, challenge: Challenge) -> dict:
    row = game._challenges.get(challenge.id)
    passed = bool(row and row.passed_at)
    revealed = row.hints_revealed if row else 0
    can_reveal, reveal_reason = game.can_reveal_solution(challenge) if row else (False, "")
    if row is None:
        needed = int(game.rules.get("reveal_after_failed_attempts", 3))
        reveal_reason = (
            "Independent assessments have no solution reveal. The reference solution opens once you pass."
            if challenge.independent
            else f"Available after {needed} failed submissions."
        )
    base_xp = store.xp_for(challenge)
    factor = game.xp_factor(row) if row else 1.0
    show_solution = passed or bool(row and row.solution_revealed)
    return {
        "id": challenge.id,
        "lesson_id": challenge.lesson_id,
        "stage": challenge.stage,
        "title": challenge.title,
        "type": challenge.type,
        "brief_mode": challenge.brief_mode,
        "language": challenge.language,
        "independent": challenge.independent,
        "npc": challenge.npc,
        "brief": challenge.brief,
        "acceptance": challenge.acceptance,
        "concepts": _concepts(store, game, challenge.concepts),
        "revisits": _concepts(store, game, challenge.revisits),
        "starter": challenge.starter,
        "draft": row.draft if row else None,
        "datasets": [*challenge.datasets, *challenge.files],
        "market_environments": market_environments.available(store, challenge),
        "checks": list(check_outline(challenge.checks_source)),
        "hints": {
            "total": len(challenge.hints),
            "cap": game.hint_cap(challenge),
            "revealed": challenge.hints[:revealed],
        },
        "passed": passed,
        "submissions": row.submissions if row else 0,
        "failed_submissions": row.failed_submissions if row else 0,
        "solution_revealed": bool(row and row.solution_revealed),
        "can_reveal": {"allowed": can_reveal and not passed, "reason": reveal_reason},
        "xp": {"base": base_xp, "factor": factor, "available": round(base_xp * factor), "awarded": row.xp_awarded if row else 0},
        "understanding": _questions(challenge.understanding, row.understanding if row else {}) if passed else [],
        "understanding_pending": passed
        and bool(challenge.understanding)
        and not (row and row.understanding_done_at)
        and challenge.stage != "review",
        "solution": challenge.solution if show_solution else None,
        "passed_code": row.passed_code if row else None,
        "debrief": challenge.debrief if passed else "",
    }


def lesson_payload(store: ContentStore, game: Game, lesson: Lesson) -> dict:
    row = game._lessons.get(lesson.id)
    module = store.module_of(lesson.id)
    ref = store.lesson_refs.get(lesson.id)
    explore = None
    if lesson.explore is not None:
        done = set(row.experiments or []) if row else set()
        explore = {
            "intro": lesson.explore.intro,
            "widget": lesson.explore.widget,
            "widget_params": lesson.explore.widget_params,
            "starter": lesson.explore.starter,
            "language": lesson.explore.language,
            "datasets": [*lesson.explore.datasets, *lesson.explore.files],
            "code": (row.explore_code if row and row.explore_code else lesson.explore.starter),
            "skipped": bool(row and row.explore_skipped),
            "experiments": [
                {
                    "id": e.id,
                    "prompt": e.prompt,
                    "done": e.id in done,
                    "insight": e.insight if e.id in done else "",
                }
                for e in lesson.explore.experiments
            ],
        }
    return {
        "id": lesson.id,
        "module_id": lesson.module_id,
        "module_name": module.name if module else lesson.module_id,
        "track": module.track if module else lesson.module_id[:1],
        "kind": lesson.kind,
        "title": lesson.title,
        "npc": lesson.npc,
        "location": lesson.location,
        "estimated_minutes": lesson.estimated_minutes,
        "context": ref.context if ref else "",
        "ticket": lesson.ticket.model_dump(),
        "status": game.lesson_status(lesson.id),
        "understand": {
            "markdown": lesson.understand,
            "questions": _questions(lesson.questions, row.answers if row else {}),
        },
        "explore": explore,
        "stages": [
            {
                "id": stage.id,
                "kind": stage.kind,
                "label": stage.label,
                "challenge_id": stage.challenge_id,
                "done": game.stage_done(lesson, stage.id),
                "unlocked": game.stage_unlocked(lesson, stage.id),
            }
            for stage in lesson.stages
        ],
        "challenges": {
            stage_id: challenge_payload(store, game, challenge) for stage_id, challenge in lesson.challenges.items()
        },
        "capability": lesson.capability.model_dump() if lesson.capability else None,
        "debrief": [line.model_dump() for line in lesson.debrief],
        "concepts": _concepts(store, game, store.lesson_concepts(lesson.id)),
        "fast_track": game.fast_track_status(lesson),
    }


def curriculum_payload(store: ContentStore) -> dict:
    """The whole curriculum map: every track, module and lesson, authored or planned."""
    tracks = []
    for track in store.meta.get("tracks", []):
        modules = []
        for module in store.modules.values():
            if module.track != track["id"]:
                continue
            modules.append(
                {
                    "id": module.id,
                    "name": module.name,
                    "summary": module.summary,
                    "tier": module.tier,
                    "stage": module.stage,
                    "milestone": module.milestone,
                    "location": module.location,
                    "requires": module.requires,
                    "independence": module.independence,
                    "environment": module.environment,
                    "outcome": module.outcome,
                    "lessons": [
                        {
                            "id": ref.id,
                            "name": ref.name,
                            "kind": ref.kind,
                            "topics": ref.topics,
                            "concepts": [{"id": cid, "name": name} for cid, name in ref.concepts.items()],
                            "revisits": ref.revisits,
                            "context": ref.context,
                            "milestone": ref.milestone or module.milestone,
                            "authored": ref.id in store.lessons,
                        }
                        for ref in module.lessons
                    ],
                }
            )
        tracks.append({**track, "modules": modules})
    lessons_brief = {
        lesson.id: {
            "id": lesson.id,
            "title": lesson.title,
            "kind": lesson.kind,
            "npc": lesson.npc,
            "location": lesson.location,
            "module_id": lesson.module_id,
            "environment": store.environment_of(lesson.id),
            "estimated_minutes": lesson.estimated_minutes,
            "ticket": {"subject": lesson.ticket.subject, "summary": lesson.ticket.summary},
            "dialog": [line.model_dump() for line in lesson.ticket.dialog],
            "debrief": [line.model_dump() for line in lesson.debrief],
            "capability": lesson.capability.model_dump() if lesson.capability else None,
            "stages": [{"id": s.id, "label": s.label, "kind": s.kind} for s in lesson.stages],
        }
        for lesson in store.lessons.values()
    }
    return {
        "firm": store.meta.get("firm", {}),
        "ranks": store.meta.get("ranks", []),
        "stages": store.meta.get("stages", []),
        "independence": store.meta.get("independence", {}),
        "locations": store.meta.get("locations", []),
        "cast": store.meta.get("cast", []),
        "intro": store.meta.get("intro", []),
        "rules": store.meta.get("rules", {}),
        "tracks": tracks,
        "capstones": [c.model_dump() for c in store.capstones.values()],
        "lessons": lessons_brief,
        "totals": {
            "modules": len(store.modules),
            "lessons": len(store.lesson_refs),
            "concepts": len(store.concepts),
            "authored_lessons": len(store.lessons),
            "authored_challenges": len(store.challenges),
        },
        "problems": store.problems,
    }
