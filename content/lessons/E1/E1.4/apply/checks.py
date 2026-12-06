from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.embeddings")
def primary(s):
    expect.equal(s.call("semantic_rank", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0]},{"id":"B","embedding":[0.0,1.0]}])), [{"id":"A","score":1.0,"access":"research"},{"id":"B","score":0.0,"access":"research"}], what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.embeddings")
def boundary(s):
    expect.equal(s.call("semantic_rank", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0]},{"id":"B","embedding":[0.0,1.0]}])), [{"id":"A","score":1.0,"access":"research"},{"id":"B","score":0.0,"access":"research"}], what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.embeddings")
def callable_interface(s):
    expect.true(callable(s.fn("semantic_rank")), "semantic_rank must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.embeddings")
def invalid(s):
    expect.raises(Exception, s.fn("semantic_rank"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.embeddings")
def deterministic(s):
    expect.equal(s.call("semantic_rank", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0]},{"id":"B","embedding":[0.0,1.0]}])), s.call("semantic_rank", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0]},{"id":"B","embedding":[0.0,1.0]}])), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.embeddings", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("semantic_rank", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0]},{"id":"B","embedding":[0.0,1.0]}]))
    expect.equal(result, [{"id":"A","score":1.0,"access":"research"},{"id":"B","score":0.0,"access":"research"}], what="hidden boundary")
