from qcheck import check, expect

PLAN={"max_steps":5,"max_cost_usd":2.0,"tasks":[
 {"id":"filings","depends_on":[],"cost_usd":0.5,"priority":1,"verified":True},
 {"id":"ratios","depends_on":["filings"],"cost_usd":0.4,"priority":1,"verified":True},
 {"id":"note","depends_on":["ratios"],"cost_usd":0.3,"priority":1,"verified":True}]}

@check("A dependency plan executes in order", concept="agent.planning")
def order(s):
    got=s.call("analyze_e4_3_master",PLAN)
    expect.equal(got["completed"],["filings","ratios","note"],what="completed")
    expect.close(got["cost_usd"],1.2,kind="numerical",what="cost_usd")

@check("Priority breaks ties among available work", concept="agent.planning")
def priority(s):
    tasks=[{"id":"a","depends_on":[],"cost_usd":0.1,"priority":2,"verified":True},
           {"id":"b","depends_on":[],"cost_usd":0.1,"priority":1,"verified":True}]
    got=s.call("analyze_e4_3_master",dict(PLAN,tasks=tasks))
    expect.equal(got["completed"],["b","a"],what="completed")

@check("The next whole task must fit the cost budget", category="edge", concept="agent.loop_budget")
def cost_budget(s):
    got=s.call("analyze_e4_3_master",dict(PLAN,max_cost_usd=0.6))
    expect.equal(got["completed"],["filings"],what="completed")
    expect.equal(got["stop_reason"],"cost_budget",what="stop_reason")

@check("A step budget is enforced", category="edge", concept="agent.loop_budget")
def step_budget(s):
    got=s.call("analyze_e4_3_master",dict(PLAN,max_steps=2))
    expect.equal(got["stop_reason"],"step_budget",what="stop_reason")

@check("Missing dependencies block the plan", category="edge", concept="agent.reflection")
def missing(s):
    tasks=[dict(PLAN["tasks"][0],id="orphan",depends_on=["unknown"])]
    got=s.call("analyze_e4_3_master",dict(PLAN,tasks=tasks))
    expect.equal(got["blocked"],["orphan"],what="blocked")

@check("The plan remains unchanged", category="quality", concept="agent.planning")
def immutable(s):
    plan={"max_steps":2,"max_cost_usd":1.0,"tasks":[{"id":"a","depends_on":[],"cost_usd":0.1,"priority":1,"verified":True}]}
    s.expect_no_mutation("analyze_e4_3_master",plan)

@check("Hidden", hidden=True, category="edge", concept="agent.reflection",
       feedback="Cycles have no executable first task and must be reported as dependency blocks, not retried forever.")
def hidden_cycle(s):
    tasks=[{"id":"a","depends_on":["b"],"cost_usd":0.1,"priority":1,"verified":True},
           {"id":"b","depends_on":["a"],"cost_usd":0.1,"priority":1,"verified":True}]
    got=s.call("analyze_e4_3_master",dict(PLAN,tasks=tasks))
    expect.equal(got["stop_reason"],"dependency",what="stop_reason")

@check("Hidden", hidden=True, category="quality", concept="agent.loop_budget",
       feedback="Duplicate task ids and malformed budget types cannot form a reliable plan.")
def hidden_duplicates(s):
    tasks=[PLAN["tasks"][0],dict(PLAN["tasks"][0])]
    expect.raises(ValueError,s.fn("analyze_e4_3_master"),dict(PLAN,tasks=tasks))
