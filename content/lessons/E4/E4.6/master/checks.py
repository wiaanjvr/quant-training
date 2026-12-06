from qcheck import check, expect

OPS=[{"id":"price","outcome":"success","idempotent":True,"attempts_used":1,"max_attempts":3,"result":101.2},
     {"id":"fx","outcome":"timeout","idempotent":True,"attempts_used":1,"max_attempts":3},
     {"id":"send","outcome":"timeout","idempotent":False,"attempts_used":0,"max_attempts":3}]

@check("Successful tool output remains attributable", concept="agent.failure_taxonomy")
def success(s):
    expect.equal(s.call("analyze_e4_6_master",OPS)["accepted"][0]["result"],101.2,what="result")

@check("Only a timeout with capacity may retry", category="edge", concept="agent.retries_timeouts")
def retry(s):
    expect.equal(s.call("analyze_e4_6_master",OPS)["retry_ids"],["fx"],what="retry_ids")

@check("A non-idempotent timeout escalates", category="edge", concept="agent.retries_timeouts")
def unsafe_timeout(s):
    expect.equal(s.call("analyze_e4_6_master",OPS)["escalated_ids"],["send"],what="escalated_ids")

@check("Denied and invalid calls are not retried", concept="agent.failure_taxonomy")
def no_retry(s):
    ops=[dict(OPS[1],id="denied",outcome="denied"),dict(OPS[1],id="invalid",outcome="invalid")]
    got=s.call("analyze_e4_6_master",ops)
    expect.equal(got["retry_ids"],[],what="retry_ids")
    expect.equal(got["omitted_ids"],["denied","invalid"],what="omitted_ids")

@check("Exhausted retry budget escalates", category="edge", concept="agent.retries_timeouts")
def exhausted(s):
    op=dict(OPS[1],attempts_used=3)
    expect.equal(s.call("analyze_e4_6_master",[op])["escalated_ids"],["fx"],what="escalated_ids")

@check("A degraded report names missing operations", category="quality", concept="agent.graceful_degradation")
def incomplete(s):
    got=s.call("analyze_e4_6_master",OPS)
    expect.equal(got["incomplete_report"],["send"],what="incomplete_report")

@check("The operation log is preserved", category="quality", concept="agent.failure_taxonomy")
def immutable(s):
    ops=[{"id":"x","outcome":"not_found","idempotent":True,"attempts_used":0,"max_attempts":2}]
    s.expect_no_mutation("analyze_e4_6_master",ops)

@check("Hidden", hidden=True, category="edge", concept="agent.graceful_degradation",
       feedback="A success outcome without a concrete result is not complete evidence and must appear as incomplete.")
def hidden_success(s):
    op={"id":"x","outcome":"success","idempotent":True,"attempts_used":0,"max_attempts":2}
    got=s.call("analyze_e4_6_master",[op])
    expect.equal(got["incomplete_report"],["x"],what="incomplete_report")

@check("Hidden", hidden=True, category="quality", concept="agent.retries_timeouts",
       feedback="Attempt counters and operation ids are typed retry controls, and duplicate ids make the failure log ambiguous.")
def hidden_contract(s):
    expect.raises(ValueError,s.fn("analyze_e4_6_master"),[OPS[0],dict(OPS[0])])
