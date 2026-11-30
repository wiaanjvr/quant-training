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
        from app.engine.executor import Job

        result = executor.run(Job(code=lesson.explore.starter, checks=lesson.explore.checks_source))
        assert result.status == "ok", result.error
        assert result.checks_error is None, result.checks_error
        assert {c["id"] for c in result.checks} >= {e.id for e in lesson.explore.experiments}
        assert not all(c["passed"] for c in result.checks), "experiments must not be complete before the player acts"
