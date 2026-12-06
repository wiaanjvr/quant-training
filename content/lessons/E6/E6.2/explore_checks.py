from qcheck import check, expect

@check("e1", concept="ai.research_assistant")
def e1(s):
    expect.equal(s.var("expected"), 'Exclude it even when the wording matches', what="expected")

@check("e2", concept="ai.analyst_workflows")
def e2(s):
    expect.equal(s.var("control_value"), 2, what="control_value")

@check("e3", concept="ai.research_assistant")
def e3(s):
    expect.equal(s.var("failure_case"), 'The most relevant passage is permitted but belongs to another client scope', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.source_attribution")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
