from qcheck import check, expect

@check("e1", concept="ai.research_workflow")
def e1(s):
    expect.equal(s.var("expected"), 'Block the team before analyst hand-off', what="expected")

@check("e2", concept="ai.research_team_agents")
def e2(s):
    expect.equal(s.var("control_value"), 4, what="control_value")

@check("e3", concept="ai.research_workflow")
def e3(s):
    expect.equal(s.var("failure_case"), 'Retrieval and drafting complete but the challenge role is absent', what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.workflow_evaluation")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
