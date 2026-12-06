from qcheck import check, expect

E={"id":"ev-1","value":10.5,"text":"Operating margin was 10.5%.","currency":"GBP","period":"FY2026","valid_through":20261231,"verified":True}
C={"id":"c-1","type":"numeric","text":"Operating margin was 10.5%.","value":10.5,"evidence_id":"ev-1","as_of":20261205}

@check("A numeric claim reconciles to source evidence", concept="prod.numeric_verification")
def numeric(s):
    got=s.call("assess_e5_5",{"claims":[C],"evidence":[E]})
    expect.equal(got["safe_claim_ids"],["c-1"],what="safe_claim_ids")
    expect.true(got["verified"],"The number and date match.")

@check("A changed number becomes a mismatch", category="edge", concept="prod.numeric_verification")
def mismatch(s):
    got=s.call("assess_e5_5",{"claims":[dict(C,value=10.4)],"evidence":[E]})
    expect.equal(got["mismatches"],["c-1"],what="mismatches")

@check("A future statement using stale evidence is blocked", category="edge", concept="prod.claim_verification")
def stale(s):
    got=s.call("assess_e5_5",{"claims":[dict(C,as_of=20270101)],"evidence":[E]})
    expect.equal(got["stale_ids"],["c-1"],what="stale_ids")

@check("A missing citation makes the claim unsupported", category="edge", concept="prod.claim_verification")
def unsupported(s):
    got=s.call("assess_e5_5",{"claims":[dict(C,evidence_id="missing")],"evidence":[E]})
    expect.equal(got["unsupported_ids"],["c-1"],what="unsupported_ids")

@check("Unverified evidence cannot support a fluent sentence", category="edge", concept="prod.claim_verification")
def unverified(s):
    got=s.call("assess_e5_5",{"claims":[C],"evidence":[dict(E,verified=False)]})
    expect.true(got["requires_human"],"A source-verification failure needs review.")

@check("A text claim requires text and a verified source", concept="prod.uncertainty_communication")
def text(s):
    c=dict(C,type="text",value=None)
    expect.equal(s.call("assess_e5_5",{"claims":[c],"evidence":[E]})["safe_claim_ids"],["c-1"],what="safe_claim_ids")

@check("The draft and evidence are not mutated", category="quality", concept="prod.numeric_verification")
def immutable(s):
    d={"claims":[dict(C)],"evidence":[dict(E)]}; s.expect_no_mutation("assess_e5_5",d)

@check("Hidden", hidden=True, category="edge", concept="prod.numeric_verification",
       feedback="Boolean values are not financial numbers, and exact numeric equality is required by this verifier.")
def hidden_bool(s):
    got=s.call("assess_e5_5",{"claims":[dict(C,value=True)],"evidence":[E]})
    expect.equal(got["mismatches"],["c-1"],what="mismatches")

@check("Hidden", hidden=True, category="quality", concept="prod.claim_verification",
       feedback="Duplicate evidence ids would make source resolution ambiguous and must fail the batch.")
def hidden_evidence(s):
    expect.raises(ValueError,s.fn("assess_e5_5"),{"claims":[C],"evidence":[E,E]})
