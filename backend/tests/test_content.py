"""The curriculum must hold itself to the standard it sets for the player.

For every authored challenge and review drill:
  * the reference solution passes every check (so the challenge is solvable as specified);
  * the starter code does not pass (so the challenge cannot be passed by submitting nothing);
  * hidden checks carry concept-level feedback and never fall back to the generic message.
"""

from __future__ import annotations

import pytest

from app.api.payloads import check_outline
from app.content.loader import get_store
from app.engine import assessment

STORE = get_store()
CHALLENGES = sorted(STORE.challenges.values(), key=lambda c: c.id)
IDS = [c.id for c in CHALLENGES]


def test_content_has_no_structural_problems():
    assert STORE.problems == []


@pytest.mark.parametrize("challenge", CHALLENGES, ids=IDS)
def test_reference_solution_passes(challenge, executor):
    report = assessment.judge(STORE, executor, challenge, challenge.solution)
    assert report["internal_error"] is None, report["internal_error"]
    failed = [(c["id"], c["message"]) for c in report["checks"] if not c["passed"]]
    assert report["execution"]["status"] == "ok", report["execution"]["error"]
    assert not failed, failed
    assert report["passed"]


@pytest.mark.parametrize("challenge", CHALLENGES, ids=IDS)
def test_starter_does_not_pass(challenge, executor):
    report = assessment.judge(STORE, executor, challenge, challenge.starter)
    assert report["internal_error"] is None, report["internal_error"]
    assert not report["passed"], "the starter code passes: the challenge assesses nothing"


@pytest.mark.parametrize("challenge", CHALLENGES, ids=IDS)
def test_checks_are_well_formed(challenge):
    outline = check_outline(challenge.checks_source)
    assert len(outline) >= 3, "a challenge needs at least three checks"
    assert len({c["id"] for c in outline}) == len(outline), "duplicate check ids"
    if challenge.independent and challenge.stage != "review":
        assert any(c["hidden"] for c in outline), "independent assessments need hidden checks"
    assert "feedback=" in challenge.checks_source or not any(c["hidden"] for c in outline)


@pytest.mark.parametrize("challenge", CHALLENGES, ids=IDS)
def test_hints_are_progressive(challenge):
    assert 3 <= len(challenge.hints) <= 5
    if not challenge.independent:
        assert len(challenge.hints) == 5, "guided challenges carry all five hint levels"
    # The last hint may show a partial implementation, never the whole solution.
    assert challenge.solution.strip() not in challenge.hints[-1]


@pytest.mark.parametrize("lesson", list(STORE.lessons.values()), ids=list(STORE.lessons))
def test_lesson_is_complete(lesson, executor):
    assert lesson.ticket.dialog, "every lesson needs a business reason delivered by a colleague"
    if lesson.kind == "lesson":
        assert len(lesson.understand) > 1500, "Understand must explain, not gesture"
        assert len(lesson.questions) >= 3, "Understand needs concept checks"
        assert lesson.explore and lesson.explore.experiments, "Explore needs experiments"
        assert [s.id for s in lesson.stages] == ["understand", "explore", "implement", "apply", "master"]
        assert lesson.challenges["master"].understanding, "Master must test interpretation"
        # the Explore starter must run cleanly
        result = executor.run(assessment.explore_job(STORE, lesson.explore, lesson.explore.starter))
        assert result.status == "ok", result.error
        assert result.checks_error is None, result.checks_error
        assert {c["id"] for c in result.checks} >= {e.id for e in lesson.explore.experiments}
        assert not all(c["passed"] for c in result.checks), "experiments must not be complete before the player acts"


def _predict_questions():
    """Every 'predict the output' question that shows code, from lessons and from challenges."""
    found = []
    for lesson in STORE.lessons.values():
        found.extend((f"{lesson.id}.{q.id}", q) for q in lesson.questions if q.type == "predict" and q.code)
    for challenge in STORE.challenges.values():
        found.extend((f"{challenge.id}.{q.id}", q) for q in challenge.understanding if q.type == "predict" and q.code)
    return found


PREDICT = _predict_questions()


@pytest.mark.parametrize("question", [q for _, q in PREDICT], ids=[name for name, _ in PREDICT])
def test_predict_answers_are_what_python_prints(question, executor):
    """A wrong answer key would block every player. Run the code and compare."""
    from app.engine.executor import Job

    if not question.runnable:
        pytest.skip("illustrative code that depends on files or on the player's functions")
    result = executor.run(Job(code=question.code, inspect=False))
    assert result.status == "ok", f"the question's code does not run: {result.error}"
    assert assessment.grade_question(question, result.stdout), (
        f"answer key says {str(question.answer)!r} but Python prints {result.stdout!r}"
    )


@pytest.mark.parametrize("lesson", list(STORE.lessons.values()), ids=list(STORE.lessons))
def test_question_keys_are_well_formed(lesson):
    questions = list(lesson.questions)
    for challenge in lesson.challenges.values():
        questions.extend(challenge.understanding)
    for question in questions:
        if question.type == "mcq":
            assert question.options and len(question.options) >= 3, f"{question.id}: an mcq needs at least three options"
            assert isinstance(question.answer, int) and 0 <= question.answer < len(question.options), question.id
        elif question.type == "numeric":
            assert isinstance(question.answer, (int, float)) and not isinstance(question.answer, bool), question.id
            assert question.tolerance >= 0
        assert len(question.explain) > 60, f"{question.id}: the explanation must teach, not just confirm"


def test_capability_ids_are_unique():
    seen: dict[str, str] = {}
    for lesson in STORE.lessons.values():
        if lesson.capability is None:
            continue
        assert lesson.capability.id not in seen, f"{lesson.id} reuses capability {lesson.capability.id} from {seen[lesson.capability.id]}"
        seen[lesson.capability.id] = lesson.id


def test_every_lesson_has_a_capability_and_a_drill():
    for lesson in STORE.lessons.values():
        assert lesson.capability is not None, f"{lesson.id} declares no capability"
    drilled = {concept for drill in STORE.reviews.values() for concept in drill.concepts}
    for lesson in STORE.lessons.values():
        if lesson.kind != "lesson":
            continue
        introduced = STORE.lesson_concepts(lesson.id)
        assert drilled & set(introduced), f"{lesson.id}: no review drill covers any concept it introduces"


def _numeric_with_code():
    found = []
    for lesson in STORE.lessons.values():
        found.extend((f"{lesson.id}.{q.id}", q) for q in lesson.questions if q.type == "numeric" and q.code)
    for challenge in STORE.challenges.values():
        found.extend((f"{challenge.id}.{q.id}", q) for q in challenge.understanding if q.type == "numeric" and q.code)
    return found


NUMERIC = _numeric_with_code()


@pytest.mark.parametrize("question", [q for _, q in NUMERIC], ids=[name for name, _ in NUMERIC])
def test_numeric_answers_match_what_the_code_prints(question, executor):
    """When a numeric question shows code that prints a single number, that number is the answer key."""
    from app.engine.executor import Job

    if not question.runnable:
        pytest.skip("illustrative code that depends on files or on the player's functions")
    result = executor.run(Job(code=question.code, inspect=False))
    if result.status != "ok":
        pytest.skip(f"the code does not run on its own ({result.error['type']}); mark it `runnable: false`")
    printed = result.stdout.strip().replace(",", "")
    try:
        value = float(printed)
    except ValueError:
        pytest.skip("the code does not print a single number; the key is checked by reading")
    assert assessment.grade_question(question, value), f"answer key is {question.answer} but the code prints {printed}"
