from qcheck import check, expect

@check("e1", concept="ai.company_profile")
def e1(s):
    expect.equal(s.var("expected"), 'Do not merge the profiles automatically', what="expected")

@check("e2", concept="ai.entity_resolution")
def e2(s):
    expect.equal(s.var("control_value"), 1, what="control_value")

@check("e3", concept="ai.company_profile")
def e3(s):
    expect.equal(s.var("failure_case"), 'A reused ticker points to the same symbol on a different exchange', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.change_detection")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
