from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.context_window")
def primary(s):
    expect.equal(s.call("fit_context", *([{"id":"risk","tokens":900},{"id":"accounts","tokens":500}],1600,400)), {"included_ids":["risk"],"omitted_ids":["accounts"],"input_tokens":900,"headroom":300,"output_reserve":400}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.context_window")
def boundary(s):
    expect.equal(s.call("fit_context", *([{"id":"long","tokens":100},{"id":"tail","tokens":60}],120,20)), {"included_ids":["long"],"omitted_ids":["tail"],"input_tokens":100,"headroom":0,"output_reserve":20}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.context_window")
def callable_interface(s):
    expect.true(callable(s.fn("fit_context")), "fit_context must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.context_window")
def invalid(s):
    expect.raises(Exception, s.fn("fit_context"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.context_window")
def deterministic(s):
    expect.equal(s.call("fit_context", *([{"id":"risk","tokens":900},{"id":"accounts","tokens":500}],1600,400)), s.call("fit_context", *([{"id":"risk","tokens":900},{"id":"accounts","tokens":500}],1600,400)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.context_window", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("fit_context", *([{"id":"long","tokens":100},{"id":"tail","tokens":60}],120,20))
    expect.equal(result, {"included_ids":["long"],"omitted_ids":["tail"],"input_tokens":100,"headroom":0,"output_reserve":20}, what="hidden boundary")
