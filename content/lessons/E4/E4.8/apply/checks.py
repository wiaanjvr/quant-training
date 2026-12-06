from qcheck import check, expect

A = {'item_id': 'a', 'score': 0.91, 'source_id': 'filing-2026-09', 'age_days': 4, 'permitted': True, 'status': 'ok', 'cost_usd': 0.12, 'latency_ms': 850, 'idempotency_key': 'key-a'}
B = {'item_id': 'b', 'score': 0.91, 'source_id': 'note-2026-10', 'age_days': 4, 'permitted': True, 'status': 'ok', 'cost_usd': 0.12, 'latency_ms': 850, 'idempotency_key': 'key-b'}

@check("Every accepted item remains attributable", concept="agent.orchestrator_workers")
def accepted(s):
    got=s.call("analyze_e4_8_apply", [A, B])
    expect.equal(got["accepted_ids"], ["a", "b"], what="accepted_ids")
    expect.equal(got["accepted_count"], 2, what="accepted_count")

@check("Exact replay is idempotent", category="edge", concept="agent.orchestrator_workers")
def idempotent(s):
    got=s.call("analyze_e4_8_apply", [A, dict(A)])
    expect.equal(got["duplicate_count"], 1, what="duplicate_count")
    expect.equal(got["accepted_count"], 1, what="accepted_count")

@check("A reused operation key with changed evidence is a conflict", category="edge", concept="agent.orchestrator_workers")
def conflict(s):
    changed=dict(A, score=0.99)
    got=s.call("analyze_e4_8_apply", [A, changed])
    expect.equal(got["conflict_ids"], ["a"], what="conflict_ids")
    expect.true(got["requires_human"], "Conflicts require reconciliation.")

@check("Timeouts stay visible rather than becoming silent successes", category="edge", concept="agent.orchestrator_workers")
def timeout(s):
    got=s.call("analyze_e4_8_apply", [dict(A, status="timeout")])
    expect.equal(got["retry_ids"], ["a"], what="retry_ids")

@check("Permission failures and stale evidence are separated", category="edge", concept="agent.orchestrator_workers")
def separated(s):
    got=s.call("analyze_e4_8_apply", [dict(A, permitted=False), dict(B, age_days=99)])
    expect.equal(got["blocked_ids"], ["a"], what="blocked_ids")
    reasons={d["item_id"]:d["reason"] for d in got["decisions"]}
    expect.true("stale" in reasons["b"], "Stale evidence must explain why it abstained.")

@check("Batch costs and latency are measured once per unique operation", category="numerical", concept="agent.orchestrator_workers")
def totals(s):
    got=s.call("analyze_e4_8_apply", [A, B, dict(A)])
    expect.close(got["total_cost_usd"], 0.24, kind="numerical", what="total_cost_usd")
    expect.close(got["total_latency_ms"], 1700.0, kind="numerical", what="total_latency_ms")

@check("Input records are preserved", category="quality", concept="agent.orchestrator_workers")
def no_mutation(s):
    records=[dict(A), dict(B)]
    s.expect_no_mutation("analyze_e4_8_apply", records)

@check("Hidden check", hidden=True, category="edge", concept="agent.orchestrator_workers", feedback="The same item can have several permission, freshness and operating boundaries. Malformed states and changed idempotent payloads must fail closed.")
def hidden_types(s):
    expect.raises(ValueError, s.fn("analyze_e4_8_apply"), [dict(A, status="unknown")])
