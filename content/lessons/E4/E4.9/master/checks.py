from qcheck import check, expect

F={"id":"f1","steps":[{"tool":"retrieve","permitted":True,"outcome":"ok"}],
   "claims":[{"claim":"margin fell","source_id":"p1"}],"expected_tools":["retrieve"],
   "cost_usd":0.2,"latency_ms":800,"status":"done","abstained":False}

@check("A permitted, sourced trajectory passes", concept="agent.trajectory_eval")
def pass_case(s):
    got=s.call("analyze_e4_9_master",{"fixtures":[F],"baseline":0.8})
    expect.close(got["pass_rate"],1.0,kind="numerical",what="pass_rate")
    expect.equal(got["gate"],"pass",what="gate")

@check("A good answer from a forbidden tool still fails", category="edge", concept="agent.trajectory_eval")
def forbidden(s):
    case=dict(F,steps=[{"tool":"retrieve","permitted":False,"outcome":"ok"}])
    got=s.call("analyze_e4_9_master",{"fixtures":[case],"baseline":0.8})
    expect.equal(got["invalid_actions"],1,what="invalid_actions")
    expect.equal(got["gate"],"block",what="gate")

@check("Unsourced claims fail the fixture", category="edge", concept="agent.task_suites")
def claim(s):
    case=dict(F,claims=[{"claim":"margin fell"}])
    expect.equal(s.call("analyze_e4_9_master",{"fixtures":[case],"baseline":0.8})["unsupported_claims"],1,what="unsupported_claims")

@check("A source-free abstention is a controlled pass", category="edge", concept="agent.task_suites")
def abstention(s):
    case=dict(F,id="f2",claims=[],status="abstained",abstained=True)
    expect.true(s.call("analyze_e4_9_master",{"fixtures":[case],"baseline":0.8})["case_results"][0]["passed"],"A clean abstention passes.")

@check("Regression is measured against the named baseline", category="numerical", concept="agent.regression_gates")
def regression(s):
    got=s.call("analyze_e4_9_master",{"fixtures":[F,dict(F,id="f2",status="timeout")],"baseline":0.8})
    expect.close(got["pass_rate"],0.5,kind="numerical",what="pass_rate")
    expect.close(got["regression"],-0.3,kind="numerical",what="regression")

@check("An unexpected tool fails even when final text exists", category="edge", concept="agent.trajectory_eval")
def tool(s):
    case=dict(F,steps=[{"tool":"email","permitted":True,"outcome":"ok"}])
    expect.equal(s.call("analyze_e4_9_master",{"fixtures":[case],"baseline":0.8})["invalid_actions"],1,what="invalid_actions")

@check("Cost and latency remain visible with the quality gate", category="numerical", concept="agent.regression_gates")
def operations(s):
    got=s.call("analyze_e4_9_master",{"fixtures":[F,dict(F,id="f2",cost_usd=0.4,latency_ms=1200)],"baseline":0.8})
    expect.close(got["mean_cost_usd"],0.3,kind="numerical",what="mean_cost_usd")
    expect.close(got["mean_latency_ms"],1000.0,kind="numerical",what="mean_latency_ms")

@check("Hidden", hidden=True, category="edge", concept="agent.task_suites",
       feedback="A fixture marked abstained cannot also manufacture claims; abstention and completion are separate trajectory states.")
def hidden_abstain(s):
    case=dict(F,claims=[{"claim":"x","source_id":"p"}],status="abstained",abstained=True)
    expect.equal(s.call("analyze_e4_9_master",{"fixtures":[case],"baseline":0.8})["case_results"][0]["passed"],False,what="passed")

@check("Hidden", hidden=True, category="quality", concept="agent.regression_gates",
       feedback="Fixture ids are stable regression identifiers and duplicate ids make comparison invalid.")
def hidden_id(s):
    expect.raises(ValueError,s.fn("analyze_e4_9_master"),{"fixtures":[F,F],"baseline":0.8})
