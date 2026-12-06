from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.model_selection")
def primary(s):
    expect.equal(s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True)), {"model":"compact","reason":"cheapest eligible","eligible":["compact"],"task":"language_check","authority":"draft_only","confidence":0.6,"schema_valid":True,"fallback":"large","limitations":"a route chooses among measured candidates and does not create investment authority"}, what="route_with_fallback primary result")

@check("The interface is callable", category="quality", concept="llm.model_selection")
def interface(s):
    expect.true(callable(s.fn("route_with_fallback")), "route_with_fallback must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.model_selection")
def repeat(s):
    expect.equal(s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True)), s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.model_selection")
def malformed(s):
    expect.raises(Exception, s.fn("route_with_fallback"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.model_selection")
def reviewable(s):
    expect.true(isinstance(s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.model_selection")
def boundary(s):
    result=s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.model_selection", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True))
    expect.equal(got, {"model":"compact","reason":"cheapest eligible","eligible":["compact"],"task":"language_check","authority":"draft_only","confidence":0.6,"schema_valid":True,"fallback":"large","limitations":"a route chooses among measured candidates and does not create investment authority"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.model_selection", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("route_with_fallback", *("language_check",{"compact":{"quality":0.85,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.98,"cost_usd":0.03,"latency_s":2}},0.6,True))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
