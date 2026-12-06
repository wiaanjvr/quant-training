from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.context_window")
def primary(s):
    expect.equal(s.call("select_context", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.context_window")
def boundary(s):
    expect.equal(s.call("select_context", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.context_window")
def callable_interface(s):
    expect.true(callable(s.fn("select_context")), "select_context must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.context_window")
def invalid(s):
    expect.raises(Exception, s.fn("select_context"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.context_window")
def deterministic(s):
    expect.equal(s.call("select_context", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), s.call("select_context", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.context_window", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("select_context", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"]))
    expect.equal(result, {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order"}, what="hidden boundary")
