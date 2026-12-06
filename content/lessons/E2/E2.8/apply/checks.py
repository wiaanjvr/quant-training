from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.model_selection")
def primary(s):
    expect.equal(s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}})), {"model":"compact","reason":"cheapest eligible","eligible":["compact"],"task":"language_check","authority":"draft_only"}, what="route_task primary result")

@check("The interface is callable", category="quality", concept="llm.model_selection")
def interface(s):
    expect.true(callable(s.fn("route_task")), "route_task must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.model_selection")
def repeat(s):
    expect.equal(s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}})), s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}})), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.model_selection")
def malformed(s):
    expect.raises(Exception, s.fn("route_task"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.model_selection")
def reviewable(s):
    expect.true(isinstance(s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}})), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.model_selection")
def boundary(s):
    result=s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}}))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.model_selection", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("route_task", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}}))
    expect.equal(got, {"model":"compact","reason":"cheapest eligible","eligible":["compact"],"task":"language_check","authority":"draft_only"}, what="hidden contract result")
