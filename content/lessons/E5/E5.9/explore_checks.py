from qcheck import check, expect

@check("e1", concept="prod.release_strategies")
def e1(s):
    expect.equal(s.var("expected"), 'Restore the previous release pointer', what="expected")

@check("e2", concept="prod.degradation_modes")
def e2(s):
    expect.equal(s.var("control_value"), 0, what="control_value")

@check("e3", concept="prod.release_strategies")
def e3(s):
    expect.equal(s.var("failure_case"), 'A full release has a supported-claim rate above its threshold', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.incident_response")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
