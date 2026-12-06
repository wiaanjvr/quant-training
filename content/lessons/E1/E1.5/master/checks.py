from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.attention")
def primary(s):
    expect.equal(s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12)), {"tokens":[{"token_index":0,"weights":[0.6697615493266569,0.3302384506733431],"output":[3.3209538026933725]}],"normalised":True,"position_included":False,"limitations":"attention is not a causal or citation-level explanation"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.attention")
def boundary(s):
    expect.equal(s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12)), {"tokens":[{"token_index":0,"weights":[0.6697615493266569,0.3302384506733431],"output":[3.3209538026933725]}],"normalised":True,"position_included":False,"limitations":"attention is not a causal or citation-level explanation"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.attention")
def callable_interface(s):
    expect.true(callable(s.fn("audit_attention")), "audit_attention must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.attention")
def invalid(s):
    expect.raises(Exception, s.fn("audit_attention"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.attention")
def deterministic(s):
    expect.equal(s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12)), s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.attention", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12))
    expect.equal(result, {"tokens":[{"token_index":0,"weights":[0.6697615493266569,0.3302384506733431],"output":[3.3209538026933725]}],"normalised":True,"position_included":False,"limitations":"attention is not a causal or citation-level explanation"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.attention", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("audit_attention", *([[1.0,0.0]],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]],1e-12))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
