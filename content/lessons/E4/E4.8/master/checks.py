from qcheck import check, expect

M=[{"task":"filing","role":"retrieval","company_id":"NB","claim":"revenue 100","source_id":"f-1","cost_usd":0.10,"latency_ms":200},
   {"task":"ratios","role":"calculation","company_id":"NB","claim":"margin 10%","source_id":"calc-1","cost_usd":0.05,"latency_ms":100},
   {"task":"review","role":"review","company_id":"NB","claim":"evidence is consistent","source_id":"calc-1","cost_usd":0.08,"latency_ms":300}]
WF={"expected_tasks":["filing","ratios","review"],"max_cost_usd":0.5,"max_latency_ms":500,"messages":M}

@check("Compatible specialist messages join", concept="agent.message_contracts")
def join(s):
    got=s.call("analyze_e4_8_master",WF)
    expect.true(got["ready"],"The complete compatible team is ready.")
    expect.close(got["cost_usd"],0.23,kind="numerical",what="cost_usd")
    expect.close(got["latency_ms"],300.0,kind="numerical",what="latency_ms")

@check("A missing worker prevents release", category="edge", concept="agent.orchestrator_workers")
def missing(s):
    got=s.call("analyze_e4_8_master",dict(WF,messages=M[:-1]))
    expect.equal(got["missing_tasks"],["review"],what="missing_tasks")
    expect.true(not got["ready"],"A missing sceptical review blocks.")

@check("Exact worker replays are deduplicated", category="edge", concept="agent.message_contracts")
def duplicate(s):
    got=s.call("analyze_e4_8_master",dict(WF,messages=M+[dict(M[0])]))
    expect.equal(got["duplicates"],1,what="duplicates")
    expect.close(got["cost_usd"],0.23,kind="numerical",what="cost_usd")

@check("A changed worker message is a conflict", category="edge", concept="agent.message_contracts")
def conflict(s):
    changed=dict(M[0],claim="revenue 101")
    got=s.call("analyze_e4_8_master",dict(WF,messages=M+[changed]))
    expect.equal(got["conflicts"],["filing"],what="conflicts")

@check("Workers cannot silently change company", category="edge", concept="agent.orchestrator_workers")
def company(s):
    changed=dict(M[1],company_id="OTHER")
    expect.true(not s.call("analyze_e4_8_master",dict(WF,messages=[M[0],changed,M[2]]))["ready"],"Issuer mismatch blocks.")

@check("Critical-path latency and summed cost are both measured", category="numerical", concept="agent.multi_agent_costs")
def budget(s):
    got=s.call("analyze_e4_8_master",dict(WF,max_latency_ms=250,max_cost_usd=0.22))
    expect.true(got["over_budget"],"Either budget crossing blocks the join.")

@check("The workflow input is not mutated", category="quality", concept="agent.orchestrator_workers")
def immutable(s):
    s.expect_no_mutation("analyze_e4_8_master",{"expected_tasks":["review"],"max_cost_usd":1.0,"max_latency_ms":1000,"messages":[dict(M[2])]})

@check("Hidden", hidden=True, category="edge", concept="agent.multi_agent_costs",
       feedback="Exactly one sceptical reviewer is required; zero or several reviews make the orchestration policy incomplete.")
def hidden_review(s):
    second=dict(M[2],task="review-2")
    got=s.call("analyze_e4_8_master",dict(WF,expected_tasks=["filing","ratios","review","review-2"],messages=M+[second]))
    expect.true(not got["ready"],"Two reviewers exceed the intended policy.")

@check("Hidden", hidden=True, category="quality", concept="agent.message_contracts",
       feedback="A malformed worker metric cannot become an apparently cheap message.")
def hidden_metric(s):
    expect.raises(ValueError,s.fn("analyze_e4_8_master"),dict(WF,messages=[dict(M[0],cost_usd=True)]+M[1:]))
