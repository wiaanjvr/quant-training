from qcheck import check, expect

E = {'item_id': 'case-1', 'score': 0.91, 'source_id': 'filing-2026-09', 'age_days': 4, 'permitted': True, 'status': 'ok', 'cost_usd': 0.12, 'latency_ms': 850, 'idempotency_key': 'key-case-1'}

@check("A fresh, permitted event is accepted", concept="prod.ai_reference_architecture")
def accepted(s):
    got=s.call("implement_e5_1", E)
    expect.equal(got["decision"], "accept", what="decision")
    expect.true(got["source_id"] == "filing-2026-09", "The decision must retain provenance.")

@check("Evidence beyond the freshness limit abstains", category="edge", concept="prod.ai_reference_architecture")
def stale(s):
    stale=dict(E, age_days=31)
    expect.equal(s.call("implement_e5_1", stale)["decision"], "abstain", what="decision")

@check("A permission denial overrides a perfect score", category="edge", concept="prod.ai_reference_architecture")
def permission(s):
    denied=dict(E, score=1.0, permitted=False)
    expect.equal(s.call("implement_e5_1", denied)["decision"], "blocked", what="decision")

@check("A timeout is an uncertain idempotent retry", category="edge", concept="prod.ai_reference_architecture")
def timeout(s):
    timed=dict(E, status="timeout")
    got=s.call("implement_e5_1", timed)
    expect.equal(got["decision"], "retry", what="decision")
    expect.true("idempotent" in got["reason"], "The retry reason must name idempotency.")

@check("A stale source cannot be rescued by a low threshold", hidden=True, category="edge", concept="prod.ai_reference_architecture", feedback="Freshness and permission are independent gates. Check stale and denied evidence before quality.")
def hidden_stale(s):
    got=s.call("implement_e5_1", dict(E, age_days=400, score=1.0), threshold=0.0)
    expect.equal(got["decision"], "abstain", what="decision")

@check("Cost and latency limits are enforced", category="numerical", concept="prod.ai_reference_architecture")
def budgets(s):
    expect.equal(s.call("implement_e5_1", dict(E, cost_usd=1.1), max_cost_usd=1.0)["decision"], "blocked", what="decision")
    expect.equal(s.call("implement_e5_1", dict(E, latency_ms=5001), max_latency_ms=5000)["decision"], "blocked", what="decision")

@check("Malformed typed input fails closed", category="quality", concept="prod.ai_reference_architecture")
def invalid(s):
    expect.raises(ValueError, s.fn("implement_e5_1"), dict(E, score=float("nan")))
    expect.raises(ValueError, s.fn("implement_e5_1"), dict(E, permitted=1))
