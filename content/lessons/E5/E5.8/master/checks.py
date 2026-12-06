from qcheck import check, expect

R=[{"id":"a","accepted":True,"model_usd":0.2,"retrieval_usd":0.1,"tokens":1000,"latency_ms":800,"review_minutes":6,"cached_tokens":0,"route":"small"},
   {"id":"b","accepted":False,"model_usd":0.5,"retrieval_usd":0.1,"tokens":3000,"latency_ms":1800,"review_minutes":12,"cached_tokens":500,"route":"large"}]

@check("Analyst review is part of total and unit cost", category="numerical", concept="prod.unit_economics")
def cost(s):
    got=s.call("assess_e5_8",{"runs":R,"review_hourly_usd":60.0,"quality_target":0.5})
    expect.close(got["total_cost_usd"],18.9,kind="numerical",what="total_cost_usd")
    expect.close(got["unit_cost_usd"],18.9,kind="numerical",what="unit_cost_usd")

@check("A target and USD 1.50 unit cap determine keep", concept="prod.cost_levers")
def keep(s):
    got=s.call("assess_e5_8",{"runs":R,"review_hourly_usd":1.0,"quality_target":0.5})
    expect.equal(got["decision"],"keep",what="decision")

@check("Rejected output is not a free cost denominator", category="edge", concept="prod.unit_economics")
def accepted(s):
    got=s.call("assess_e5_8",{"runs":[dict(R[0],accepted=False)],"review_hourly_usd":60.0,"quality_target":0.5})
    expect.equal(got["decision"],"insufficient",what="decision")
    expect.true(got["unit_cost_usd"] is None,"No accepted output has no unit cost.")

@check("Nearest-rank p95 exposes the tail", category="numerical", concept="prod.cost_attribution")
def p95(s):
    runs=[dict(R[0],id=str(i),latency_ms=i*100) for i in range(1,21)]
    expect.close(s.call("assess_e5_8",{"runs":runs,"review_hourly_usd":0,"quality_target":0.8})["p95_latency_ms"],1900.0,kind="numerical",what="p95_latency_ms")

@check("Cost is attributable by route", category="numerical", concept="prod.cost_attribution")
def route(s):
    got=s.call("assess_e5_8",{"runs":R,"review_hourly_usd":0,"quality_target":0.5})
    expect.close(got["cost_by_route"]["small"],0.3,kind="numerical",what="small")
    expect.close(got["cost_by_route"]["large"],0.6,kind="numerical",what="large")

@check("Cache savings remain distinct from billable total", concept="prod.cost_levers")
def cache(s):
    expect.equal(s.call("assess_e5_8",{"runs":R,"review_hourly_usd":60,"quality_target":0.5})["cache_savings_tokens"],500,what="cache_savings_tokens")

@check("The run ledger is not changed", category="quality", concept="prod.unit_economics")
def immutable(s):
    report={"runs":[dict(R[0])],"review_hourly_usd":60,"quality_target":0.8}
    s.expect_no_mutation("assess_e5_8",report)

@check("Hidden", hidden=True, category="edge", concept="prod.unit_economics",
       feedback="Accepted output, review cost and the exact USD 1.50 cap all affect the unit-economics decision.")
def hidden_cap(s):
    runs=[dict(R[0],review_minutes=72)]
    expect.equal(s.call("assess_e5_8",{"runs":runs,"review_hourly_usd":1,"quality_target":0.8})["decision"],"keep",what="decision")

@check("Hidden", hidden=True, category="quality", concept="prod.cost_attribution",
       feedback="Money, token and time measures must be finite and non-negative before computing p95 or cost per accepted report.")
def hidden_metric(s):
    expect.raises(ValueError,s.fn("assess_e5_8"),{"runs":[dict(R[0],latency_ms=True)],"review_hourly_usd":60,"quality_target":0.5})
