from qcheck import check, expect

@check("e1", concept="agent.loop")
def e1(s):
    expect.equal(s.var("expected"), 'Do not execute actions beyond the budget', what="expected")

@check("e2", concept="agent.workflow_vs_agent")
def e2(s):
    expect.equal(s.var("control_value"), 4, what="control_value")

@check("e3", concept="agent.loop")
def e3(s):
    expect.equal(s.var("failure_case"), 'A finish arrives after a four-step budget', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.workflow_vs_agent")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
