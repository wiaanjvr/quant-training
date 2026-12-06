from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.context_window")
def primary(s):
    expect.equal(s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order","complete":True,"stateful_memory":False,"limitations":"fitting a sequence does not ensure every position is attended to equally"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.context_window")
def boundary(s):
    expect.equal(s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order","complete":True,"stateful_memory":False,"limitations":"fitting a sequence does not ensure every position is attended to equally"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.context_window")
def callable_interface(s):
    expect.true(callable(s.fn("audit_context_window")), "audit_context_window must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.context_window")
def invalid(s):
    expect.raises(Exception, s.fn("audit_context_window"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.context_window")
def deterministic(s):
    expect.equal(s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"])), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.context_window", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"]))
    expect.equal(result, {"included_ids":["accounts","risk"],"omitted_ids":[],"input_tokens":1100,"headroom":0,"output_reserve":100,"required_missing":[],"strategy":"required evidence before optional similarity order","complete":True,"stateful_memory":False,"limitations":"fitting a sequence does not ensure every position is attended to equally"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.context_window", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("audit_context_window", *([{"id":"accounts","tokens":500,"relevance":0.8},{"id":"risk","tokens":600,"relevance":0.7}],1200,100,["accounts"]))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
