from qcheck import check, expect

E = {"item_id":"filing-1", "supported":True, "permitted":True, "status":"ok", "age_days":4}

@check("A controlled event is accepted", concept="ai.statement_extraction")
def accepted(s):
    expect.equal(s.call("review_e6_1_ai_statement_extraction", E)["decision"], "accept", what="decision")

@check("A timeout is not a silent success", category="edge", concept="ai.statement_extraction")
def timeout(s):
    got=s.call("review_e6_1_ai_statement_extraction", dict(E, status="timeout"))
    expect.equal(got["decision"], "retry", what="decision")

@check("A permission denial overrides supporting evidence", category="edge", concept="ai.statement_extraction")
def denied(s):
    got=s.call("review_e6_1_ai_statement_extraction", dict(E, permitted=False, supported=True))
    expect.equal(got["decision"], "blocked", what="decision")
    expect.true(got["requires_human"], "Denied work requires a named review decision.")

@check("Stale or unsupported evidence abstains", category="edge", concept="ai.statement_extraction")
def abstains(s):
    expect.equal(s.call("review_e6_1_ai_statement_extraction", dict(E, age_days=31))["decision"], "abstain", what="decision")
    expect.equal(s.call("review_e6_1_ai_statement_extraction", dict(E, supported=False))["decision"], "abstain", what="decision")

@check("Conflicting state is explicit", category="edge", concept="ai.statement_extraction")
def conflict(s):
    expect.equal(s.call("review_e6_1_ai_statement_extraction", dict(E, status="conflict"))["decision"], "conflict", what="decision")

@check("Malformed state and the caller object are protected", category="quality", concept="ai.statement_extraction")
def malformed(s):
    expect.raises(ValueError, s.fn("review_e6_1_ai_statement_extraction"), dict(E, permitted=1))
    s.expect_no_mutation("review_e6_1_ai_statement_extraction", dict(E))
