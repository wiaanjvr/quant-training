from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.model_selection")
def primary(s):
    expect.equal(s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0)), {"model":"compact","reason":"cheapest eligible","eligible":["compact","large"]}, what="select_model primary result")

@check("The interface is callable", category="quality", concept="llm.model_selection")
def interface(s):
    expect.true(callable(s.fn("select_model")), "select_model must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.model_selection")
def repeat(s):
    expect.equal(s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0)), s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.model_selection")
def malformed(s):
    expect.raises(Exception, s.fn("select_model"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.model_selection")
def reviewable(s):
    expect.true(isinstance(s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.model_selection")
def boundary(s):
    result=s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.model_selection", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("select_model", *({"compact":{"quality":0.91,"cost_usd":0.005,"latency_s":0.5},"large":{"quality":0.96,"cost_usd":0.03,"latency_s":2.0}},0.90,0.05,2.0))
    expect.equal(got, {"model":"compact","reason":"cheapest eligible","eligible":["compact","large"]}, what="hidden contract result")
