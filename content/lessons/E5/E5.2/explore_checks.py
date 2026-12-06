from qcheck import check, expect

@check("e1", concept="prod.model_gateway")
def e1(s):
    expect.equal(s.var("expected"), 'Exclude it rather than call it a fallback', what="expected")

@check("e2", concept="prod.quota_rate_control")
def e2(s):
    expect.equal(s.var("control_value"), 2, what="control_value")

@check("e3", concept="prod.model_gateway")
def e3(s):
    expect.equal(s.var("failure_case"), 'The cheapest provider lacks structured-output support', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="prod.provider_abstraction")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
