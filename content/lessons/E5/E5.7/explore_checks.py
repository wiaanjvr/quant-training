from qcheck import check, expect

@check("e1", concept="prod.pii_handling")
def e1(s):
    expect.equal(s.var("expected"), 'Return no private minimised record', what="expected")

@check("e2", concept="prod.data_residency_ai")
def e2(s):
    expect.equal(s.var("control_value"), 7, what="control_value")

@check("e3", concept="prod.pii_handling")
def e3(s):
    expect.equal(s.var("failure_case"), 'An AI provider is outside the approved residency regions', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.policy_guardrails")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
