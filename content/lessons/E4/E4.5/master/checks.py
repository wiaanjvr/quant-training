from qcheck import check, expect

P={"sources":["b","a"],"claims":[{"claim":"margin fell","source_id":"f-1"}],"invalid_tools":0,
   "latency_ms":900,"cost_usd":0.20,"status":"complete"}
S={"sources":["a","b"],"claims":[{"claim":"margin fell","source_id":"f-1"}],"invalid_tools":0,
   "latency_ms":700,"cost_usd":0.20,"status":"complete"}

@check("Equivalent source order is portable", concept="agent.portability")
def portable(s):
    got=s.call("analyze_e4_5_master",{"pydantic":P,"strands":S})
    expect.true(got["portable"],"Adapter metadata must not change domain evidence.")
    expect.equal(got["selected"],"strands",what="selected")

@check("PydanticAI wins an exact tie", category="edge", concept="agent.framework_tradeoffs")
def tie(s):
    out=dict(S,latency_ms=P["latency_ms"],cost_usd=P["cost_usd"])
    expect.equal(s.call("analyze_e4_5_master",{"pydantic":P,"strands":out})["selected"],"pydantic",what="selected")

@check("Different claims block portability", category="edge", concept="agent.portability")
def claims(s):
    out=dict(S,claims=[{"claim":"margin rose","source_id":"f-1"}])
    got=s.call("analyze_e4_5_master",{"pydantic":P,"strands":out})
    expect.true(not got["portable"],"Domain output mismatch is not portability.")
    expect.equal(got["selected"],"blocked",what="selected")

@check("An invalid tool blocks either adapter", category="edge", concept="agent.framework_tradeoffs")
def invalid_tool(s):
    out=dict(S,invalid_tools=1)
    expect.true(not s.call("analyze_e4_5_master",{"pydantic":P,"strands":out})["portable"],"Invalid tool trajectories fail.")

@check("Incomplete adapter status blocks selection", concept="agent.strands")
def incomplete(s):
    expect.equal(s.call("analyze_e4_5_master",{"pydantic":P,"strands":dict(S,status="timeout")})["selected"],"blocked",what="selected")

@check("Cost and latency trade-offs are explicit", category="numerical", concept="agent.framework_tradeoffs")
def tradeoff(s):
    got=s.call("analyze_e4_5_master",{"pydantic":P,"strands":S})
    expect.close(got["latency_tradeoff"],-200.0,kind="numerical",what="latency_tradeoff")

@check("The comparison remains unchanged", category="quality", concept="agent.portability")
def immutable(s):
    obj={"pydantic":dict(P),"strands":dict(S)}
    s.expect_no_mutation("analyze_e4_5_master",obj)

@check("Hidden", hidden=True, category="edge", concept="agent.strands",
       feedback="Claim tuples must carry the source id; identical words from different sources are different domain evidence.")
def hidden_source(s):
    out=dict(S,claims=[{"claim":"margin fell","source_id":"f-2"}])
    expect.true(not s.call("analyze_e4_5_master",{"pydantic":P,"strands":out})["portable"],"Source identity matters.")

@check("Hidden", hidden=True, category="quality", concept="agent.framework_tradeoffs",
       feedback="Costs and latency are finite non-negative measurements, not strings or booleans.")
def hidden_numbers(s):
    expect.raises(ValueError,s.fn("analyze_e4_5_master"),{"pydantic":P,"strands":dict(S,cost_usd=True)})
