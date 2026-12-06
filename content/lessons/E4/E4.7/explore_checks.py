from qcheck import check, expect

@check("e1", concept="agent.guardrails")
def e1(s):
    expect.equal(s.var("expected"), 'Block the advice output even if its wording is fluent', what="expected")

@check("e2", concept="agent.approval_gates")
def e2(s):
    expect.equal(s.var("control_value"), 1, what="control_value")

@check("e3", concept="agent.guardrails")
def e3(s):
    expect.equal(s.var("failure_case"), 'A draft says the client should buy now', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.advice_boundary")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
