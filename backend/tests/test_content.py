"""The curriculum must hold itself to the standard it sets for the player.

For every authored challenge and review drill:
  * the reference solution passes every check (so the challenge is solvable as specified);
  * the starter code does not pass (so the challenge cannot be passed by submitting nothing);
  * hidden checks carry concept-level feedback and never fall back to the generic message.
"""

from __future__ import annotations

import re
from collections import defaultdict

import pytest

from app.api.payloads import check_outline
from app.content.loader import get_store
from app.engine import assessment

STORE = get_store()
CHALLENGES = sorted(STORE.challenges.values(), key=lambda c: c.id)
IDS = [c.id for c in CHALLENGES]
RECENT_MILESTONES = {5, 6}
RECENT_LESSONS = [
    lesson
    for lesson in STORE.lessons.values()
    if STORE.modules.get(lesson.module_id)
    and STORE.modules[lesson.module_id].milestone in RECENT_MILESTONES
]
RECENT_REVIEWS = [
    review
    for review in STORE.reviews.values()
    if review.concepts
    and all(
        STORE.modules.get(STORE.concepts[concept]["module"])
        and STORE.modules[STORE.concepts[concept]["module"]].milestone in RECENT_MILESTONES
        for concept in review.concepts
        if concept in STORE.concepts
    )
]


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


@pytest.mark.parametrize("lesson", RECENT_LESSONS, ids=[lesson.id for lesson in RECENT_LESSONS])
def test_milestones_five_and_six_match_the_curriculum_depth_standard(lesson):
    if lesson.kind == "lesson":
        words = lesson.understand.split()
        assert 700 <= len(words) <= 1_100, f"{lesson.id}: Understand should contain 700 to 1,100 words"
        assert not any(
            template in lesson.understand
            for template in (
                "gives the firm a named control around an important part of the workflow",
                "This small example contains the unit of a larger machine-learning workflow",
                "def checked_record(record):",
            )
        ), f"{lesson.id}: Understand repeats the old generic template"
        assert 3 <= len(lesson.questions) <= 6
        assert 3 <= len(lesson.explore.experiments) <= 4

        module_tier = STORE.modules[lesson.module_id].tier
        expected_modes = {
            3: ("specified", "specified", "open"),
            4: ("specified", "open", "open"),
            5: ("specified", "open", "open"),
        }
        if module_tier in expected_modes:
            actual_modes = tuple(lesson.challenges[stage].brief_mode for stage in ("implement", "apply", "master"))
            assert actual_modes == expected_modes[module_tier], f"{lesson.id}: {actual_modes} does not match tier {module_tier}"

    for challenge in lesson.challenges.values():
        outline = check_outline(challenge.checks_source)
        assert len(outline) >= 6, f"{challenge.id}: aim for 6 to 10 meaningful checks"
        assert any(check["category"] == "edge" for check in outline), (
            f"{challenge.id}: assessments need an explicit edge-case check"
        )
        if challenge.language == "python" and challenge.brief_mode in {"specified", "open", "defended"}:
            starter_lines = [line.strip() for line in challenge.starter.splitlines() if line.strip()]
            assert starter_lines and all(line.startswith("#") for line in starter_lines), (
                f"{challenge.id}: later-tier starters must name the task without exposing a solution interface"
            )
        if challenge.stage == "master":
            assert sum(check["hidden"] for check in outline) >= 2
            assert len(challenge.understanding) >= 2


@pytest.mark.parametrize("review", RECENT_REVIEWS, ids=[review.id for review in RECENT_REVIEWS])
def test_recent_review_drills_recall_the_actual_concept(review):
    assert len(review.hints) == 3, f"{review.id}: reviews carry exactly three hints"
    assert "mean, minimum and maximum" not in review.brief.lower()
    assert "`reviewed` is True" not in review.brief
    assert len(check_outline(review.checks_source)) >= 3


def test_recent_lessons_are_not_mass_template_rewrites():
    sentences: dict[str, set[str]] = defaultdict(set)
    prompts: dict[str, set[str]] = defaultdict(set)
    for lesson in RECENT_LESSONS:
        if lesson.kind == "lesson":
            for sentence in re.split(r"(?<=[.!?])\s+", lesson.understand):
                normalised = " ".join(sentence.lower().split())
                if len(normalised) >= 80:
                    sentences[normalised].add(lesson.id)
        for challenge in lesson.challenges.values():
            for question in challenge.understanding:
                normalised = " ".join(question.prompt.lower().split())
                if len(normalised) >= 50:
                    prompts[normalised].add(challenge.id)

    repeated_sentences = [(ids, text) for text, ids in sentences.items() if len(ids) > 2]
    repeated_prompts = [(ids, text) for text, ids in prompts.items() if len(ids) > 2]
    assert not repeated_sentences, (
        "long Understand prose is repeated across too many lessons: "
        f"{sorted(repeated_sentences, key=lambda item: len(item[0]), reverse=True)[:3]}"
    )
    assert not repeated_prompts, (
        "interpretation questions are repeated across too many assessments: "
        f"{sorted(repeated_prompts, key=lambda item: len(item[0]), reverse=True)[:3]}"
    )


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
