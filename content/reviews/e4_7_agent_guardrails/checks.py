from qcheck import check, expect

E = {"item_id":"filing-1", "supported":True, "permitted":True, "status":"ok", "age_days":4}

@check("A controlled event is accepted", concept="agent.guardrails")
def accepted(s):
    expect.equal(s.call("review_e4_7_agent_guardrails", E)["decision"], "accept", what="decision")

@check("A timeout is not a silent success", category="edge", concept="agent.guardrails")
def timeout(s):
    got=s.call("review_e4_7_agent_guardrails", dict(E, status="timeout"))
    expect.equal(got["decision"], "retry", what="decision")

@check("A permission denial overrides supporting evidence", category="edge", concept="agent.guardrails")
def denied(s):
    got=s.call("review_e4_7_agent_guardrails", dict(E, permitted=False, supported=True))
    expect.equal(got["decision"], "blocked", what="decision")
    expect.true(got["requires_human"], "Denied work requires a named review decision.")

@check("Stale or unsupported evidence abstains", category="edge", concept="agent.guardrails")
def abstains(s):
    expect.equal(s.call("review_e4_7_agent_guardrails", dict(E, age_days=31))["decision"], "abstain", what="decision")
    expect.equal(s.call("review_e4_7_agent_guardrails", dict(E, supported=False))["decision"], "abstain", what="decision")

@check("Conflicting state is explicit", category="edge", concept="agent.guardrails")
def conflict(s):
    expect.equal(s.call("review_e4_7_agent_guardrails", dict(E, status="conflict"))["decision"], "conflict", what="decision")

@check("Malformed state and the caller object are protected", category="quality", concept="agent.guardrails")
def malformed(s):
    expect.raises(ValueError, s.fn("review_e4_7_agent_guardrails"), dict(E, permitted=1))
    s.expect_no_mutation("review_e4_7_agent_guardrails", dict(E))
