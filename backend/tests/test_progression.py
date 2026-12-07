"""Firm stages, sign-off and capstones, on a save carried over from the previous milestone.

The fixture is a profile exported at the end of Milestone 2 (A1, A2, A3 and A5 mastered). Importing it
and playing on is one of the standing checks in the roadmap.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.content.loader import get_store
from app.db import SessionLocal
from app.engine.progression import Game
from app.main import app
from app.models import Profile

FIXTURE = Path(__file__).parent / "fixtures" / "save_milestone2_complete.json"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def carried(client):
    save = json.loads(FIXTURE.read_text(encoding="utf-8"))
    state = client.post("/api/profiles/import", json={"save": save}).json()
    yield state
    client.delete(f"/api/profiles/{state['profile']['id']}")


def _store_with(**changes):
    store = copy.copy(get_store())
    for name, value in changes.items():
        setattr(store, name, value)
    return store


def test_a_milestone_2_save_imports_and_plays_on(carried):
    modules = carried["modules"]
    assert all(modules[m]["mastered"] for m in ("A1", "A3", "A5"))
    assert all(carried["lessons"][lesson]["status"] == "mastered" for lesson in ("A1.1", "A3.P1", "A5.B1"))
    stage_one = carried["stages"][0]
    assert stage_one["id"] == 1 and not stage_one["complete"] and not stage_one["signed_off"]
    assert {c["id"] for c in stage_one["capstones"]} == {"CAP01", "CAP02"}
    store = get_store()
    for module_id in ("C1", "B1", "B3"):
        first = store.modules[module_id].lessons[0].id
        if first in store.lessons:
            assert carried["lessons"][first]["status"] == "available", first


def test_sign_off_is_refused_until_the_stage_is_complete(client, carried):
    response = client.post(f"/api/profiles/{carried['profile']['id']}/stages/1/sign-off")
    assert response.status_code == 409
    assert "not complete" in response.json()["detail"]
    assert client.post(f"/api/profiles/{carried['profile']['id']}/stages/99/sign-off").status_code == 409


def test_a_complete_stage_is_announced_once_and_signed_off_once(carried):
    stage = {"id": 1, "name": "Test stage", "modules": ["A1", "A3"]}
    store = _store_with(meta={**get_store().meta, "stages": [stage]}, capstones={})
    with SessionLocal() as session:
        profile = session.get(Profile, carried["profile"]["id"])
        game = Game(session, profile, store)
        assert game.stage_complete(stage) and not game.stage_signed_off(1)
        game._check_stages()
        game._check_stages()
        assert [n["kind"] for n in game.notices] == ["stage_complete"]
        before = profile.xp
        notice = game.sign_off_stage(1)
        assert notice["kind"] == "stage_signed_off" and profile.xp == before + notice["xp"] > before
        assert game.stage_signed_off(1) and game.stages_state()[0]["signed_off"]
        with pytest.raises(ValueError, match="already"):
            game.sign_off_stage(1)
        session.rollback()


def test_capstones_open_only_when_their_modules_are_mastered(carried):
    real = get_store()
    lesson = real.lessons["A3.P1"].model_copy(update={"id": "CAP01", "kind": "capstone", "module_id": "CAP"})
    capstone = real.capstones["CAP01"]
    for requires, expected in ((["A3", "A5", "C2"], "locked"), (["A3", "A5"], "available")):
        store = _store_with(
            lessons={**real.lessons, "CAP01": lesson},
            capstones={**real.capstones, "CAP01": capstone.model_copy(update={"requires": requires})},
        )
        with SessionLocal() as session:
            game = Game(session, session.get(Profile, carried["profile"]["id"]), store)
            assert game.lesson_status("CAP01") == expected, requires
            session.rollback()


def test_capstone_parts_share_the_capstone_xp():
    real = get_store()
    lesson = real.lessons["A1.B1"].model_copy(update={"id": "CAP01", "kind": "capstone"})
    part = next(c for c in lesson.challenges.values()).model_copy(update={"lesson_id": "CAP01", "xp": None})
    store = _store_with(lessons={**real.lessons, "CAP01": lesson})
    parts = [s.id for s in lesson.stages if s.kind == "challenge"]
    total = sum(store.xp_for(lesson.challenges[p].model_copy(update={"lesson_id": "CAP01", "xp": None})) for p in parts)
    assert total == real.rules["xp"]["capstone"]
    assert store.xp_for(part) == real.rules["xp"]["capstone"] // len(parts)


def test_capstones_take_the_backdrop_of_their_most_advanced_module():
    store = get_store()
    assert store.environment_of("CAP01") == "markets"  # A3 (tier 1), A5 and C2 (tier 2): C2, the last of the tier
    assert store.environment_of("CAP12") == "ai"  # E6 is the only tier 5 module it requires
    assert store.environment_of("A1.1") == "programming" and store.environment_of("C1.1") == "markets"


def test_a_milestone_3_save_imports_and_plays_on(client):
    """The standing check for this milestone: a save from the end of Milestone 3 imports and plays on."""
    save = json.loads((Path(__file__).parent / "fixtures" / "save_milestone3_complete.json").read_text(encoding="utf-8"))
    state = client.post("/api/profiles/import", json={"save": save}).json()
    try:
        assert state["profile"]["rank"]["name"] == "Junior Analyst"
        assert next(s for s in state["stages"] if s["id"] == 1)["signed_off"]
        assert all(state["modules"][m]["mastered"] for m in ("B1", "B2", "B3", "B4", "C1", "C2", "C3"))
        store = get_store()
        for module_id in ("C4", "C7", "B5"):
            first = store.modules[module_id].lessons[0].id
            if first in store.lessons:
                assert state["lessons"][first]["status"] == "available", first
    finally:
        client.delete(f"/api/profiles/{state['profile']['id']}")
