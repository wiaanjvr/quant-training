from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.token_costs")
def primary(s):
    expect.equal(s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0)), {"cost_usd":13.2,"cost_per_request_usd":0.0066,"currency":"USD","input_output_units":"tokens"}, what="estimate_token_cost primary result")

@check("The interface is callable", category="quality", concept="llm.token_costs")
def interface(s):
    expect.true(callable(s.fn("estimate_token_cost")), "estimate_token_cost must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.token_costs")
def repeat(s):
    expect.equal(s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0)), s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.token_costs")
def malformed(s):
    expect.raises(Exception, s.fn("estimate_token_cost"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.token_costs")
def reviewable(s):
    expect.true(isinstance(s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.token_costs")
def boundary(s):
    result=s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.token_costs", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("estimate_token_cost", *(2000,2400,300,2.0,6.0))
    expect.equal(got, {"cost_usd":13.2,"cost_per_request_usd":0.0066,"currency":"USD","input_output_units":"tokens"}, what="hidden contract result")
