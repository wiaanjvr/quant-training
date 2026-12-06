from qcheck import check, expect

P={"id":"z-small","region":"uk","capabilities":["schema","finance"],"unit_cost_usd":0.00002,
   "healthy":True,"supports_schema":True,"max_latency_ms":3000}
REQ={"team":"research","purpose":"memo","region":"uk","required_capabilities":["schema"],
     "max_usd":1.0,"quota_remaining_usd":3.0,"providers":[P],"latency_limit_ms":4000}

@check("An eligible provider is attributed to team and purpose", concept="prod.model_gateway")
def primary(s):
    got=s.call("assess_e5_2",REQ)
    expect.equal(got["provider"],"z-small",what="provider")
    expect.equal(got["audit"]["purpose"],"memo",what="purpose")

@check("Insufficient team quota blocks without borrowing", category="edge", concept="prod.quota_rate_control")
def quota(s):
    got=s.call("assess_e5_2",dict(REQ,max_usd=4.0))
    expect.equal(got["route"],"blocked",what="route")

@check("A fallback cannot cross residency", category="edge", concept="prod.provider_abstraction")
def region(s):
    req=dict(REQ,providers=[dict(P,region="us")])
    expect.equal(s.call("assess_e5_2",req)["route"],"blocked",what="route")

@check("Required capabilities survive routing", category="edge", concept="prod.provider_abstraction")
def capability(s):
    req=dict(REQ,required_capabilities=["schema","vision"],providers=[P])
    expect.equal(s.call("assess_e5_2",req)["route"],"blocked",what="route")

@check("Healthy, schema-compatible lower cost wins", category="numerical", concept="prod.model_gateway")
def cost(s):
    cheaper=dict(P,id="a-cheap",unit_cost_usd=0.00001); got=s.call("assess_e5_2",dict(REQ,providers=[P,cheaper]))
    expect.equal(got["provider"],"a-cheap",what="provider")

@check("Latency is a provider eligibility constraint", category="edge", concept="prod.provider_abstraction")
def latency(s):
    expect.equal(s.call("assess_e5_2",dict(REQ,latency_limit_ms=2500))["route"],"blocked",what="route")

@check("The reserved amount reduces only this request's quota view", category="numerical", concept="prod.quota_rate_control")
def reserve(s):
    expect.close(s.call("assess_e5_2",REQ)["quota_remaining_usd"],2.0,kind="numerical",what="quota_remaining_usd")

@check("Hidden", hidden=True, category="edge", concept="prod.model_gateway",
       feedback="Equal provider costs require a deterministic provider id tie-breaker.")
def hidden_tie(s):
    p2=dict(P,id="a-provider"); got=s.call("assess_e5_2",dict(REQ,providers=[P,p2]))
    expect.equal(got["provider"],"a-provider",what="provider")

@check("Hidden", hidden=True, category="quality", concept="prod.provider_abstraction",
       feedback="A provider schema, health and metric types are policy evidence and cannot be coerced from malformed strings.")
def hidden_contract(s):
    bad=dict(P,healthy=1)
    expect.equal(s.call("assess_e5_2",dict(REQ,providers=[bad]))["route"],"blocked",what="route")
