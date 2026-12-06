from qcheck import check, expect

@check("e1", concept="agent.trajectory_eval")
def e1(s):
    expect.equal(s.var("expected"), 'Fail the trajectory', what="expected")

@check("e2", concept="agent.task_suites")
def e2(s):
    expect.equal(s.var("control_value"), 90, what="control_value")

@check("e3", concept="agent.trajectory_eval")
def e3(s):
    expect.equal(s.var("failure_case"), 'A final answer is correct but an unpermitted tool produced it', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="agent.regression_gates")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
