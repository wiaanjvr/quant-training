from qcheck import check, expect

@check("e1", concept="agent.orchestrator_workers")
def e1(s):
    expect.equal(s.var("expected"), 'Raise a message conflict before joining', what="expected")

@check("e2", concept="agent.message_contracts")
def e2(s):
    expect.equal(s.var("control_value"), 3, what="control_value")

@check("e3", concept="agent.orchestrator_workers")
def e3(s):
    expect.equal(s.var("failure_case"), 'Two workers return different claims for the same task id', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.multi_agent_costs")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
