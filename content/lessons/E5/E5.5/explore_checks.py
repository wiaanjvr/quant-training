from qcheck import check, expect

@check("e1", concept="prod.claim_verification")
def e1(s):
    expect.equal(s.var("expected"), 'Mark it stale and route it to review', what="expected")

@check("e2", concept="prod.numeric_verification")
def e2(s):
    expect.equal(s.var("control_value"), 0, what="control_value")

@check("e3", concept="prod.claim_verification")
def e3(s):
    expect.equal(s.var("failure_case"), "The cited filing has the correct figure for last year, not the draft's as-of date", what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.uncertainty_communication")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
