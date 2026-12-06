from qcheck import check, expect

def task(role,status="accepted",cost=0.1,lat=100):
    return {"id":role,"role":role,"company_id":"NB","as_of":20261205,"status":status,
            "source_ids":[role+"-src"],"cost_usd":cost,"latency_ms":lat,"idempotency_key":"key-"+role,"revision":1}
W={"company_id":"NB","as_of":20261205,"tasks":[task("retrieval"),task("calculation"),task("challenge"),task("draft")],
   "cost_budget_usd":0.5,"latency_budget_ms":500,"human_reviewer":"tobias"}

@check("A complete team with sceptical challenge is ready", concept="ai.research_workflow")
def ready(s):
    got=s.call("assess_e6_9",W)
    expect.true(got["ready"],"All specialist roles and a named reviewer are present.")
    expect.close(got["cost_usd"],0.4,kind="numerical",what="cost_usd")

@check("Missing challenge blocks the join", category="edge", concept="ai.research_team_agents")
def challenge(s):
    got=s.call("assess_e6_9",dict(W,tasks=[x for x in W["tasks"] if x["role"]!="challenge"]))
    expect.true(not got["ready"],"A fluent draft without sceptical review fails.")

@check("Timeout remains an unresolved retry", category="edge", concept="ai.research_workflow")
def timeout(s):
    tasks=[dict(x,status="timeout") if x["role"]=="calculation" else x for x in W["tasks"]]
    got=s.call("assess_e6_9",dict(W,tasks=tasks))
    expect.equal(got["retry_ids"],["calculation"],what="retry_ids")

@check("A different company or date is blocked", category="edge", concept="ai.workflow_evaluation")
def scope(s):
    tasks=[dict(x,company_id="OTHER") if x["role"]=="retrieval" else x for x in W["tasks"]]
    expect.equal(s.call("assess_e6_9",dict(W,tasks=tasks))["blocked_ids"],["retrieval"],what="blocked_ids")

@check("Changed evidence under one idempotency key conflicts", category="edge", concept="ai.research_team_agents")
def conflict(s):
    changed=dict(W["tasks"][0],id="retrieval-2",revision=2,idempotency_key="key-retrieval")
    got=s.call("assess_e6_9",dict(W,tasks=W["tasks"]+[changed]))
    expect.equal(got["conflict_ids"],["retrieval-2"],what="conflict_ids")

@check("Exact duplicate task messages are not charged twice", category="numerical", concept="ai.workflow_evaluation")
def duplicate(s):
    exact=dict(W["tasks"][0],id="retrieval-2")
    got=s.call("assess_e6_9",dict(W,tasks=W["tasks"]+[exact]))
    expect.equal(got["duplicate_count"],1,what="duplicate_count")
    expect.close(got["cost_usd"],0.4,kind="numerical",what="cost_usd")

@check("Critical-path latency and total cost are separate budgets", category="numerical", concept="ai.workflow_evaluation")
def budgets(s):
    got=s.call("assess_e6_9",dict(W,cost_budget_usd=0.39))
    expect.true(not got["ready"],"Team cost must fit the budget.")
    expect.equal(got["critical_latency_ms"],100,what="critical_latency_ms")

@check("Human review and authority remain explicit", category="quality", concept="ai.research_workflow")
def authority(s):
    got=s.call("assess_e6_9",dict(W,human_reviewer=None))
    expect.true(not got["ready"],"No workflow may self-approve.")
    expect.equal(got["authority"],"research_support",what="authority")

@check("Hidden", hidden=True, category="edge", concept="ai.workflow_evaluation",
       feedback="Every accepted specialist result needs at least one source; a fluent unsourced task is blocked at the join.")
def hidden_source(s):
    tasks=[dict(x,source_ids=[]) if x["role"]=="draft" else x for x in W["tasks"]]
    expect.equal(s.call("assess_e6_9",dict(W,tasks=tasks))["blocked_ids"],["draft"],what="blocked_ids")

@check("Hidden", hidden=True, category="quality", concept="ai.research_team_agents",
       feedback="Task ids and operation keys have different jobs: ids identify a record, keys establish exact replay or conflict.")
def hidden_ids(s):
    changed=dict(W["tasks"][0],revision=2)
    got=s.call("assess_e6_9",dict(W,tasks=W["tasks"]+[changed]))
    expect.equal(got["conflict_ids"],["retrieval"],what="conflict_ids")
