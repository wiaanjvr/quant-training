from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.attention")
def primary(s):
    expect.equal(s.call("scaled_dot_attention", *([1.0,0.0],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]])), {"weights":[0.6697615493266569,0.3302384506733431],"output":[3.3209538026933725]}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.attention")
def boundary(s):
    expect.equal(s.call("scaled_dot_attention", *([1.0],[[1.0],[1.0]],[[2.0],[4.0]])), {"weights":[0.5,0.5],"output":[3.0]}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.attention")
def callable_interface(s):
    expect.true(callable(s.fn("scaled_dot_attention")), "scaled_dot_attention must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.attention")
def invalid(s):
    expect.raises(Exception, s.fn("scaled_dot_attention"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.attention")
def deterministic(s):
    expect.equal(s.call("scaled_dot_attention", *([1.0,0.0],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]])), s.call("scaled_dot_attention", *([1.0,0.0],[[1.0,0.0],[0.0,1.0]],[[2.0],[6.0]])), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.attention", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("scaled_dot_attention", *([1.0],[[1.0],[1.0]],[[2.0],[4.0]]))
    expect.equal(result, {"weights":[0.5,0.5],"output":[3.0]}, what="hidden boundary")
