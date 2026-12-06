from qcheck import check, expect

R={"version":"prompt-v7","previous_version":"prompt-v6","mode":"canary","exposure_percent":10,
   "checks":[{"name":"quality","value":0.94,"higher_is_better":True},
             {"name":"unsupported_claim_rate","value":0.01,"higher_is_better":False},
             {"name":"unit_cost_usd","value":0.7,"higher_is_better":False},
             {"name":"latency_ms","value":4200,"higher_is_better":False}],
   "thresholds":{"quality":0.9,"unsupported_claim_rate":0.02,"unit_cost_usd":0.8,"latency_ms":5000},
   "incident":None}

@check("A passing canary advances", concept="prod.release_strategies")
def advance(s):
    got=s.call("assess_e5_9",R)
    expect.equal(got["action"],"advance",what="action")
    expect.equal(got["release_pointer"],"prompt-v7",what="release_pointer")

@check("A failed canary rolls back the pointer", category="edge", concept="prod.degradation_modes")
def rollback(s):
    checks=[dict(R["checks"][0],value=0.85)]+R["checks"][1:]
    got=s.call("assess_e5_9",dict(R,checks=checks))
    expect.equal(got["action"],"rollback",what="action")
    expect.equal(got["release_pointer"],"prompt-v6",what="release_pointer")

@check("Shadow release observes without exposure", concept="prod.release_strategies")
def shadow(s):
    got=s.call("assess_e5_9",dict(R,mode="shadow",exposure_percent=0))
    expect.equal(got["action"],"hold",what="action")

@check("A failed full release is rolled back, not normalised away", category="edge", concept="prod.ai_monitoring")
def full(s):
    checks=[dict(R["checks"][1],value=0.03)]+[R["checks"][0]]+R["checks"][2:]
    expect.equal(s.call("assess_e5_9",dict(R,mode="full",checks=checks))["action"],"rollback",what="action")

@check("A critical incident changes owner and degraded mode", category="edge", concept="prod.incident_response")
def incident(s):
    got=s.call("assess_e5_9",dict(R,incident="client-data-leak"))
    expect.equal(got["action"],"incident",what="action")
    expect.equal(got["owner"],"incident_commander",what="owner")
    expect.equal(got["degraded_mode"],"retrieval_only_notice",what="degraded_mode")

@check("Every failed check maps to a runbook", category="quality", concept="prod.incident_response")
def runbook(s):
    checks=[dict(R["checks"][0],value=0.8),dict(R["checks"][2],value=0.9)]+R["checks"][1:2]+R["checks"][3:]
    got=s.call("assess_e5_9",dict(R,checks=checks))
    expect.equal(got["failed_checks"],["quality","unit_cost_usd"],what="failed_checks")
    expect.equal(got["runbook_ids"],["rb-quality","rb-unit-cost-usd"],what="runbook_ids")

@check("The release definition is unchanged", category="quality", concept="prod.release_strategies")
def immutable(s):
    release=dict(R,checks=[dict(x) for x in R["checks"]],thresholds=dict(R["thresholds"]))
    s.expect_no_mutation("assess_e5_9",release)

@check("Hidden", hidden=True, category="edge", concept="prod.degradation_modes",
       feedback="Rollback and incident response set exposure to zero and point to the previous stable release.")
def hidden_zero(s):
    got=s.call("assess_e5_9",dict(R,incident="provider leak"))
    expect.equal(got["exposure_percent"],0,what="exposure_percent")

@check("Hidden", hidden=True, category="quality", concept="prod.ai_monitoring",
       feedback="Each monitored check requires an explicit threshold in the same unit, and malformed metrics must fail closed.")
def hidden_threshold(s):
    expect.raises(ValueError,s.fn("assess_e5_9"),dict(R,thresholds={}))
