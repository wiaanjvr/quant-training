from qcheck import check, expect

@check("e1", concept="ai.nl_to_screen")
def e1(s):
    expect.equal(s.var("expected"), 'Reject the criterion, not fabricate a membership', what="expected")

@check("e2", concept="ai.screen_explanations")
def e2(s):
    expect.equal(s.var("control_value"), 2, what="control_value")

@check("e3", concept="ai.nl_to_screen")
def e3(s):
    expect.equal(s.var("failure_case"), 'A proposed criterion names a ratio outside the field whitelist', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.deterministic_core")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
