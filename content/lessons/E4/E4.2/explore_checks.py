from qcheck import check, expect

@check("e1", concept="agent.tool_design")
def e1(s):
    expect.equal(s.var("expected"), 'Block the unit mismatch before arithmetic', what="expected")

@check("e2", concept="agent.pydantic_ai")
def e2(s):
    expect.equal(s.var("control_value"), 2, what="control_value")

@check("e3", concept="agent.tool_design")
def e3(s):
    expect.equal(s.var("failure_case"), 'Revenue is supplied as GBP thousands to a GBP millions tool', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.testing_agents")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
