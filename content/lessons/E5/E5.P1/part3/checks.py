from qcheck import check, expect

A = {'item_id': 'a', 'score': 0.91, 'source_id': 'filing-2026-09', 'age_days': 4, 'permitted': True, 'status': 'ok', 'cost_usd': 0.12, 'latency_ms': 850, 'idempotency_key': 'key-a'}
SCENARIO = {"records":[A], "human_signoff":True, "max_total_cost_usd":2.0, "max_total_latency_ms":5000}

@check("A complete, signed-off control envelope is ready", concept="prod.ai_reference_architecture")
def ready(s):
    got=s.call("e5_p1_part3", SCENARIO)
    expect.equal(got["status"], "ready", what="status")
    expect.equal(got["evidence"]["accepted_ids"], ["a"], what="accepted_ids")

@check("Missing human sign-off blocks release", concept="prod.model_gateway")
def signoff(s):
    got=s.call("e5_p1_part3", dict(SCENARIO, human_signoff=False))
    expect.equal(got["status"], "blocked", what="status")
    expect.true(got["human_signoff_required"], "A blocked result requires a named human decision.")

@check("Aggregate cost and latency budgets can block a valid item", category="edge", concept="prod.ai_reference_architecture")
def aggregate_budget(s):
    got=s.call("e5_p1_part3", dict(SCENARIO, max_total_latency_ms=849))
    expect.equal(got["status"], "blocked", what="status")
    expect.true(got["evidence"]["budget_ok"] is False, "The evidence must show the failed aggregate budget.")

@check("Any denied, stale or timed-out event keeps release blocked", category="edge", concept="prod.model_gateway")
def exceptions(s):
    records=[dict(A, item_id="denied", idempotency_key="k-denied", permitted=False),
             dict(A, item_id="stale", idempotency_key="k-stale", age_days=31),
             dict(A, item_id="timed", idempotency_key="k-timed", status="timeout")]
    got=s.call("e5_p1_part3", dict(SCENARIO, records=records))
    expect.equal(got["status"], "blocked", what="status")
    expect.equal(got["evidence"]["retry_ids"], ["timed"], what="retry_ids")

@check("An idempotency conflict is explicit evidence", category="edge", concept="prod.ai_reference_architecture")
def conflicts(s):
    b=dict(A, score=0.99)
    got=s.call("e5_p1_part3", dict(SCENARIO, records=[A, b]))
    expect.equal(got["status"], "blocked", what="status")
    expect.equal(got["evidence"]["conflict_ids"], ["a"], what="conflict_ids")

@check("The result names its investment and research limits", category="quality", concept="prod.model_gateway")
def limitations(s):
    text=s.call("e5_p1_part3", SCENARIO)["limitations"].lower()
    expect.true("future performance" in text and "suitability" in text and "execution authority" in text, "The deliverable must preserve the research-support boundary.")

@check("The scenario is not mutated", category="quality", concept="prod.ai_reference_architecture")
def no_mutation(s):
    scenario={"records":[dict(A)], "human_signoff":True, "max_total_cost_usd":2.0, "max_total_latency_ms":5000}
    s.expect_no_mutation("e5_p1_part3", scenario)

@check("Hidden check", hidden=True, category="edge", concept="prod.ai_reference_architecture", feedback="Malformed booleans and aggregate limits must fail closed instead of coercing a release decision.")
def hidden_types(s):
    expect.raises(ValueError, s.fn("e5_p1_part3"), dict(SCENARIO, human_signoff=1))
    expect.raises(ValueError, s.fn("e5_p1_part3"), dict(SCENARIO, max_total_cost_usd=float("nan")))

@check("Hidden check", hidden=True, category="edge", concept="prod.model_gateway", feedback="Permission and freshness are independent controls, and an exact idempotent replay may not consume work twice.")
def hidden_replay(s):
    got=s.call("e5_p1_part3", dict(SCENARIO, records=[A, dict(A)]))
    expect.equal(got["evidence"]["duplicate_count"], 1, what="duplicate_count")
    expect.equal(got["evidence"]["cost_usd"], 0.12, what="cost_usd")
