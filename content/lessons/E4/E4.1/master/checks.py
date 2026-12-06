from qcheck import check, expect

RUN = {"question":"What changed at Northbridge?","max_steps":4,"actions":[
    {"kind":"retrieve","query":"Northbridge 2026 filing","permitted":True},
    {"kind":"finish","claim":"Revenue guidance narrowed.","citations":["filing-12"],"permitted":True},
    {"kind":"retrieve","query":"must not run","permitted":True}]}

@check("A cited finish closes the loop", concept="agent.loop")
def finish(s):
    got=s.call("analyze_e4_1_master", RUN)
    expect.equal(got["stop_reason"],"finished",what="stop_reason")
    expect.equal(got["queries"],["Northbridge 2026 filing"],what="queries")
    expect.equal(got["executed_steps"],2,what="executed_steps")

@check("A step budget is a visible stop", category="edge", concept="agent.loop")
def budget(s):
    run=dict(RUN,max_steps=1,actions=[{"kind":"retrieve","query":"one","permitted":True}])
    got=s.call("analyze_e4_1_master",run)
    expect.equal(got["stop_reason"],"step_budget",what="stop_reason")
    expect.true(got["review_required"],"A budget stop needs review.")

@check("An unsupported finish is blocked", category="edge", concept="agent.loop")
def unsupported(s):
    run=dict(RUN,actions=[{"kind":"finish","claim":"Profitable forever","citations":[],"permitted":True}])
    expect.equal(s.call("analyze_e4_1_master",run)["stop_reason"],"blocked",what="stop_reason")

@check("Permission denial stops before a query", category="edge", concept="agent.workflow_vs_agent")
def permission(s):
    run=dict(RUN,actions=[{"kind":"retrieve","query":"private memo","permitted":False}])
    got=s.call("analyze_e4_1_master",run)
    expect.equal(got["queries"],[],what="queries")
    expect.equal(got["stop_reason"],"blocked",what="stop_reason")

@check("Abstention is a terminal state", category="edge", concept="agent.workflow_vs_agent")
def abstain(s):
    run=dict(RUN,actions=[{"kind":"abstain","permitted":True}])
    expect.equal(s.call("analyze_e4_1_master",run)["stop_reason"],"abstained",what="stop_reason")

@check("The action trace is not mutated", category="quality", concept="agent.loop")
def immutable(s):
    run={"question":"Q","max_steps":2,"actions":[{"kind":"retrieve","query":"q","permitted":True}]}
    s.expect_no_mutation("analyze_e4_1_master",run)

@check("Hidden", hidden=True, category="edge", concept="agent.loop",
       feedback="Unknown actions and exact budget boundaries must stop the loop without treating later actions as executed.")
def hidden_action(s):
    run=dict(RUN,actions=[{"kind":"unknown","permitted":True},{"kind":"abstain","permitted":True}])
    got=s.call("analyze_e4_1_master",run)
    expect.equal(got["executed_steps"],1,what="executed_steps")
    expect.equal(got["stop_reason"],"blocked",what="stop_reason")

@check("Hidden", hidden=True, category="quality", concept="agent.workflow_vs_agent",
       feedback="A completed, cited finish must retain citations while malformed questions and limits raise ValueError.")
def hidden_contract(s):
    expect.raises(ValueError,s.fn("analyze_e4_1_master"),dict(RUN,max_steps=True))
