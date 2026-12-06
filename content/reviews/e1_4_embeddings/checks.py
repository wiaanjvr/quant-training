from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.embeddings")
def primary(s):
    expect.equal(s.call("cosine", *([1.0,0.0],[3.0,4.0])), 0.6, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.embeddings")
def boundary(s):
    expect.equal(s.call("cosine", *([1.0,1.0],[1.0,1.0])), 1.0, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.embeddings")
def callable_interface(s):
    expect.true(callable(s.fn("cosine")), "cosine must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.embeddings")
def invalid(s):
    expect.raises(Exception, s.fn("cosine"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.embeddings")
def deterministic(s):
    expect.equal(s.call("cosine", *([1.0,0.0],[3.0,4.0])), s.call("cosine", *([1.0,0.0],[3.0,4.0])), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.embeddings", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("cosine", *([1.0,1.0],[1.0,1.0]))
    expect.equal(result, 1.0, what="hidden boundary")
