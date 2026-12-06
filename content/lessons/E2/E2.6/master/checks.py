from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.token_costs")
def primary(s):
    expect.equal(s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0)), {"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0,"maximum_usd":15.0,"maximum_p95_seconds":3.0,"approved":True,"limitations":"quoted rates and timing are measured for this workload, provider and date"}, what="approve_batch_budget primary result")

@check("The interface is callable", category="quality", concept="llm.token_costs")
def interface(s):
    expect.true(callable(s.fn("approve_batch_budget")), "approve_batch_budget must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.token_costs")
def repeat(s):
    expect.equal(s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0)), s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.token_costs")
def malformed(s):
    expect.raises(Exception, s.fn("approve_batch_budget"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.token_costs")
def reviewable(s):
    expect.true(isinstance(s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.token_costs")
def boundary(s):
    result=s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.token_costs", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0))
    expect.equal(got, {"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0,"maximum_usd":15.0,"maximum_p95_seconds":3.0,"approved":True,"limitations":"quoted rates and timing are measured for this workload, provider and date"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.token_costs", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("approve_batch_budget", *({"cost_usd":13.2,"meets_deadline":True,"seconds_per_request":2.0},15.0,3.0))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
