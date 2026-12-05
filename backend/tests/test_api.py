"""End-to-end through the HTTP API: one player works through lesson A1.1."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.content.loader import get_store
from app.main import app

STORE = get_store()
LESSON = STORE.lessons["A1.1"]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def pid(client):
    return client.post("/api/profiles", json={"name": "Test Analyst"}).json()["profile"]["id"]


def url(pid, path):
    return f"/api/profiles/{pid}{path}"


def test_health_and_curriculum(client):
    health = client.get("/api/health").json()
    assert health["ok"] and health["content"]["lessons_authored"] >= 1
    curriculum = client.get("/api/curriculum").json()
    assert curriculum["firm"]["name"].startswith("Vale & Harrow")
    assert "A1.1" in curriculum["lessons"]


def test_ml_experiment_and_model_card_persistence(client, pid):
    experiment = client.post(url(pid, "/ml/experiments"), json={
        "name": "ridge_2026",
        "challenge_id": "D2.4.implement",
        "parameters": {"alpha": 0.5},
        "metrics": {"brier": 0.12},
        "seed": 2026,
        "tags": ["time_aware"],
        "baseline_name": "majority",
        "baseline_metric": 0.18,
        "validation": "rolling time split",
    })
    assert experiment.status_code == 200
    run = experiment.json()
    assert run["seed"] == 2026 and run["metrics"]["brier"] == 0.12
    assert len(client.get(url(pid, "/ml/experiments")).json()) >= 1

    card = client.post(url(pid, "/ml/model-cards"), json={
        "name": "Dividend cut watch",
        "challenge_id": "D2.B1.part1",
        "intended_use": "Research support",
        "limitations": "Historical performance is not proof of future performance.",
        "validation": "Time-ordered held-out period",
        "baseline": "Payout-cover rule",
        "metrics": {"brier": 0.12},
        "seed": 2026,
    })
    assert card.status_code == 200
    assert len(client.get(url(pid, "/ml/model-cards")).json()) >= 1
    assert client.delete(url(pid, f"/ml/experiments/{run['id']}")).status_code == 200
    assert client.delete(url(pid, f"/ml/model-cards/{card.json()['id']}")).status_code == 200


def test_ai_gateway_traces_vector_search_and_evaluations(client, pid):
    gateway = client.post(url(pid, "/ai/gateway"), json={
        "prompt": "Summarise Carrick Freight guidance",
        "model": "recorded",
        "max_tokens": 128,
        "token_budget": 512,
        "name": "Guidance trace",
    })
    assert gateway.status_code == 200
    trace = gateway.json()
    assert trace["cached"] is True
    assert trace["usage"]["total_tokens"] <= 512
    assert len(client.get(url(pid, "/ai/traces")).json()) >= 1

    search = client.post(url(pid, "/ai/vector-search"), json={
        "query": "Carrick guidance",
        "documents": [
            {"id": "a", "text": "Carrick Freight guidance unchanged"},
            {"id": "b", "text": "Amberley Industries margin stable"},
        ],
        "top_k": 1,
    })
    assert search.status_code == 200
    assert search.json()["results"][0]["id"] == "a"

    retrieval = client.post(url(pid, "/ai/evaluations/retrieval"), json={
        "name": "Golden set",
        "rankings": {"q": ["d1", "d2"]},
        "relevant_by_query": {"q": ["d1"]},
        "k": 2,
    })
    assert retrieval.status_code == 200
    assert retrieval.json()["metrics"]["recall_at_k"] == 1.0

    rubric = client.post(url(pid, "/ai/evaluations/rubric"), json={
        "name": "Sourced guidance",
        "answer": "Guidance remained unchanged and the source was the earnings release.",
        "rubric": [
            {"name": "guidance", "required_terms": ["guidance"], "forbidden_terms": ["guaranteed"], "weight": 1},
            {"name": "source", "required_terms": ["earnings release"], "forbidden_terms": [], "weight": 1},
        ],
    })
    assert rubric.status_code == 200
    assert rubric.json()["metrics"]["passed"] is True


def test_market_environment_choices_are_only_offered_for_replayable_challenges():
    from app.engine import assessment, market_environments

    base = STORE.challenges["A1.1.implement"]
    replayable = STORE.challenges["C8.6.implement"]
    assert market_environments.available(STORE, base) == []
    choices = market_environments.available(STORE, replayable)
    assert len(choices) == 6 and {item["id"] for item in choices} == {
        "calm_bull", "bear", "high_volatility", "regime_change", "rate_shock", "liquidity_crisis"
    }
    job = assessment.job_for(STORE, replayable, "pass", with_checks=False, environment="bear")
    assert job.market_environment == "bear"
    assert all(path.exists() for path in job.files.values())
    with pytest.raises(ValueError, match="standard market data"):
        assessment.job_for(STORE, base, "pass", with_checks=False, environment="bear")
    with pytest.raises(ValueError, match="Unknown market environment"):
        assessment.job_for(STORE, replayable, "pass", with_checks=False, environment="not-a-market")
    sql = STORE.challenges["A5.B1.part3"]
    assert sql.language == "sql"
    assert market_environments.available(STORE, sql) == []
    with pytest.raises(ValueError, match="standard market data"):
        assessment.job_for(STORE, sql, "SELECT 1", with_checks=False, environment="bear")


def test_new_player_starts_with_one_available_ticket(client, pid):
    state = client.get(url(pid, "/state")).json()
    assert state["profile"]["xp"] == 0 and state["profile"]["rank"]["name"] == "Apprentice"
    assert state["lessons"]["A1.1"]["status"] == "available"
    assert all(v["status"] in ("locked", "planned") for k, v in state["lessons"].items() if k != "A1.1")


def test_stages_are_locked_until_the_ticket_is_collected(client, pid):
    response = client.post(url(pid, "/challenges/A1.1.implement/submit"), json={"code": "x = 1"})
    assert response.status_code == 409
    state = client.post(url(pid, "/lessons/A1.1/accept")).json()
    assert state["lessons"]["A1.1"]["status"] == "active"
    assert state["lessons"]["A1.1"]["stages"]["understand"]["unlocked"]
    assert not state["lessons"]["A1.1"]["stages"]["explore"]["unlocked"]


def test_lesson_payload_never_leaks_answers_or_solutions(client, pid):
    lesson = client.get(url(pid, "/lessons/A1.1")).json()
    assert all("answer" not in q and "explain" not in q for q in lesson["understand"]["questions"])
    implement = lesson["challenges"]["implement"]
    assert implement["solution"] is None and implement["hints"]["revealed"] == []
    assert any(c["hidden"] and c["title"] == "Hidden check" for c in implement["checks"])
    assert "0.84" not in str(lesson)  # a hidden check input


def test_understand_requires_correct_answers(client, pid):
    first = LESSON.questions[0]
    wrong = client.post(url(pid, "/lessons/A1.1/answer"), json={"question_id": first.id, "answer": "nonsense"}).json()
    assert not wrong["correct"] and wrong["explain"] is None
    for question in LESSON.questions:
        reply = client.post(
            url(pid, "/lessons/A1.1/answer"), json={"question_id": question.id, "answer": question.answer}
        ).json()
        assert reply["correct"] and reply["explain"]
    state = reply["state"]
    assert state["lessons"]["A1.1"]["stages"]["understand"]["done"]
    assert state["profile"]["xp"] == 10
    assert state["concepts"]["py.float_precision"]["state"] == "introduced"


def test_explore_detects_experiments(client, pid):
    code = LESSON.explore.starter + "\nannual_rate = 0.12\n"
    reply = client.post(url(pid, "/lessons/A1.1/explore/run"), json={"code": code}).json()
    assert reply["execution"]["status"] == "ok" and reply["newly_detected"] == ["e1"]
    code += "drift = 0.1 + 0.2 - 0.3\nround_trip = 1.5 * 0.5 - 1\n"
    reply = client.post(url(pid, "/lessons/A1.1/explore/run"), json={"code": code}).json()
    assert set(reply["newly_detected"]) == {"e2", "e3"}
    assert reply["state"]["lessons"]["A1.1"]["stages"]["explore"]["done"]
    assert reply["state"]["profile"]["xp"] == 20


def test_failed_submission_teaches_and_hints_cost_xp(client, pid):
    percent = "def simple_return(a, b):\n    return (b - a) / a * 100\n\ndef total_return(a, b, i):\n    return 0\n"
    reply = client.post(url(pid, "/challenges/A1.1.implement/submit"), json={"code": percent}).json()
    assert not reply["report"]["passed"] and reply["outcome"]["xp"] == 0
    gain = next(c for c in reply["report"]["checks"] if c["id"] == "gain")
    assert "should give 0.1, but it gave 10.0" in gain["message"] and "decimal" in gain["message"]

    broken = client.post(url(pid, "/challenges/A1.1.implement/submit"), json={"code": "def simple_return(a, b)\n"}).json()
    assert broken["report"]["execution"]["explanation"]["title"] == "A colon is missing"

    hint = client.post(url(pid, "/challenges/A1.1.implement/hint")).json()
    assert hint["level"] == 1 and hint["challenge"]["xp"]["available"] == 27
    assert not hint["challenge"]["can_reveal"]["allowed"]


def test_pass_awards_xp_once_and_opens_the_next_stage(client, pid):
    solution = STORE.challenges["A1.1.implement"].solution
    reply = client.post(url(pid, "/challenges/A1.1.implement/submit"), json={"code": solution}).json()
    assert reply["report"]["passed"] and reply["outcome"]["first_pass"] and reply["outcome"]["xp"] == 27
    assert reply["challenge"]["solution"] and reply["challenge"]["debrief"]
    assert reply["state"]["lessons"]["A1.1"]["stages"]["apply"]["unlocked"]
    again = client.post(url(pid, "/challenges/A1.1.implement/submit"), json={"code": solution}).json()
    assert again["outcome"]["xp"] == 0 and again["state"]["profile"]["xp"] == reply["state"]["profile"]["xp"]


def _answer_all(client, pid, challenge_id):
    reply = None
    for question in STORE.challenges[challenge_id].understanding:
        reply = client.post(
            url(pid, f"/challenges/{challenge_id}/answer"), json={"question_id": question.id, "answer": question.answer}
        ).json()
        assert reply["correct"]
    return reply


def test_master_has_capped_hints_no_reveal_and_needs_interpretation(client, pid):
    apply = STORE.challenges["A1.1.apply"]
    reply = client.post(url(pid, "/challenges/A1.1.apply/submit"), json={"code": apply.solution}).json()
    assert reply["report"]["passed"] and reply["challenge"]["understanding_pending"]
    assert not reply["state"]["lessons"]["A1.1"]["stages"]["apply"]["done"]  # interpretation still owed
    assert _answer_all(client, pid, "A1.1.apply")["stage_complete"]

    assert client.post(url(pid, "/challenges/A1.1.master/reveal")).status_code == 409
    levels = [client.post(url(pid, "/challenges/A1.1.master/hint")).status_code for _ in range(4)]
    assert levels == [200, 200, 200, 409]

    master = STORE.challenges["A1.1.master"]
    reply = client.post(url(pid, "/challenges/A1.1.master/submit"), json={"code": master.solution}).json()
    assert reply["report"]["passed"] and reply["outcome"]["xp"] == 42  # 60 less three hint levels
    assert reply["state"]["lessons"]["A1.1"]["status"] == "active"
    final = _answer_all(client, pid, "A1.1.master")
    state = final["state"]
    assert state["lessons"]["A1.1"]["status"] == "mastered"
    assert state["concepts"]["fin.compounding"]["state"] == "mastered"
    assert [c["id"] for c in state["capabilities"]] == ["returns_toolkit"]
    kinds = {n["kind"] for n in state["notices"]}
    assert {"lesson_mastered", "capability"} <= kinds
    assert state["profile"]["rank"]["name"] == "Apprentice"  # XP alone never promotes


def test_mastery_unlocks_the_next_lesson_only_if_authored(client, pid):
    state = client.get(url(pid, "/state")).json()
    if "A1.2" in state["lessons"]:
        assert state["lessons"]["A1.2"]["status"] == "available"


def test_spaced_repetition_schedules_reviews(client, pid):
    state = client.get(url(pid, "/state")).json()
    assert state["reviews"] == []  # nothing is due on the day of mastery
    state = client.post(url(pid, "/debug/advance"), json={"days": 2}).json()
    drills = [d for d in STORE.reviews.values() if set(d.concepts) & set(STORE.lesson_concepts("A1.1"))]
    if not drills:
        pytest.skip("no review drills authored for A1.1 concepts yet")
    assert state["reviews"], "mastered concepts with drills should come due"
    review = state["reviews"][0]
    drill = STORE.reviews[review["drill_id"]]
    failed = client.post(url(pid, f"/challenges/{drill.id}/submit"), json={"code": drill.starter}).json()
    assert not failed["report"]["passed"]
    concept = review["concepts"][0]
    assert failed["state"]["concepts"][concept]["weak"]
    passed = client.post(url(pid, f"/challenges/{drill.id}/submit"), json={"code": drill.solution}).json()
    assert passed["report"]["passed"] and not passed["outcome"]["review"]["clean"]
    assert passed["outcome"]["review"]["next_due_days"] == 1
    assert all(r["drill_id"] != drill.id for r in passed["state"]["reviews"])


def test_export_and_import_round_trip(client, pid):
    save = client.get(url(pid, "/export")).json()
    assert save["format"] == "quantum-save"
    assert "ml_experiments" in save
    assert "ml_model_cards" in save
    assert "ai_traces" in save
    assert "ai_evaluations" in save
    restored = client.post("/api/profiles/import", json={"save": save}).json()
    original = client.get(url(pid, "/state")).json()
    assert restored["profile"]["id"] != pid
    assert restored["profile"]["xp"] == original["profile"]["xp"]
    assert restored["lessons"]["A1.1"]["status"] == "mastered"
    assert restored["concepts"].keys() == original["concepts"].keys()
    assert client.post("/api/profiles/import", json={"save": {"format": "nope"}}).status_code == 400
    assert client.delete(f"/api/profiles/{restored['profile']['id']}").status_code == 200


def test_fast_track_needs_a_clean_first_pass_and_never_skips_master(client):
    if "A1.2" not in STORE.lessons:
        pytest.skip("A1.2 not authored")
    pid2 = client.post("/api/profiles", json={"name": "Fast Tracker"}).json()["profile"]["id"]

    def play(lesson_id, fast):
        lesson = STORE.lessons[lesson_id]
        client.post(url(pid2, f"/lessons/{lesson_id}/accept"))
        assert client.post(url(pid2, f"/lessons/{lesson_id}/fast-track")).status_code == 409  # before the checks
        if not fast:
            first = lesson.questions[0]
            client.post(url(pid2, f"/lessons/{lesson_id}/answer"), json={"question_id": first.id, "answer": "wrong"})
        for question in lesson.questions:
            client.post(url(pid2, f"/lessons/{lesson_id}/answer"), json={"question_id": question.id, "answer": question.answer})
        return client.post(url(pid2, f"/lessons/{lesson_id}/fast-track"))

    reply = play("A1.1", fast=True)
    assert reply.status_code == 200
    stages = reply.json()["state"]["lessons"]["A1.1"]["stages"]
    assert stages["apply"]["done"] and stages["master"]["unlocked"] and not stages["master"]["done"]
    assert reply.json()["state"]["profile"]["xp"] == 10  # only Understand paid
    assert reply.json()["state"]["lessons"]["A1.1"]["status"] == "active"  # Master is still owed
    master = STORE.challenges["A1.1.master"]
    client.post(url(pid2, "/challenges/A1.1.master/submit"), json={"code": master.solution})
    for question in master.understanding:
        final = client.post(url(pid2, "/challenges/A1.1.master/answer"), json={"question_id": question.id, "answer": question.answer}).json()
    assert final["state"]["lessons"]["A1.1"]["status"] == "mastered"

    assert play("A1.2", fast=False).status_code == 409  # a wrong first answer closes the fast track
    client.delete(f"/api/profiles/{pid2}")


def test_ml_style_run_job_can_report_progress_and_cancel(client):
    job_pid = client.post("/api/profiles", json={"name": "ML Job Analyst"}).json()["profile"]["id"]
    client.post(url(job_pid, "/lessons/A1.1/accept"))
    for question in LESSON.questions:
        client.post(
            url(job_pid, "/lessons/A1.1/answer"),
            json={"question_id": question.id, "answer": question.answer},
        )
    client.post(url(job_pid, "/lessons/A1.1/explore/skip"))
    started = client.post(
        url(job_pid, "/challenges/A1.1.implement/jobs/run"),
        json={"code": "while True:\n    pass\n"},
    )
    assert started.status_code == 200
    job = started.json()
    assert job["status"] in ("running", "cancelled")
    cancelled = client.delete(url(job_pid, f"/ml/jobs/{job['id']}"))
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    client.delete(f"/api/profiles/{job_pid}")


def test_sql_errors_are_explained_as_concepts():
    from app.engine import error_tutor

    text = error_tutor.explain({"type": "OperationalError", "message": "misuse of aggregate: sum()", "line": 2, "phase": "sql"})
    assert "HAVING" in text["concept"] and "sum" not in text["ask"].lower()
    missing = error_tutor.explain({"type": "OperationalError", "message": "no such column: sectr", "line": 1, "phase": "sql"})
    assert "sectr" in missing["what"]
