from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.embeddings")
def primary(s):
    expect.equal(s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2)), {"results":[{"id":"A","score":1.0,"access":"research"}],"visible_count":1,"limitation":"similarity is a rank signal and does not verify negation, recency or truth"}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.embeddings")
def boundary(s):
    expect.equal(s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2)), {"results":[{"id":"A","score":1.0,"access":"research"}],"visible_count":1,"limitation":"similarity is a rank signal and does not verify negation, recency or truth"}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.embeddings")
def callable_interface(s):
    expect.true(callable(s.fn("permissioned_semantic_search")), "permissioned_semantic_search must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.embeddings")
def invalid(s):
    expect.raises(Exception, s.fn("permissioned_semantic_search"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.embeddings")
def deterministic(s):
    expect.equal(s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2)), s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.embeddings", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2))
    expect.equal(result, {"results":[{"id":"A","score":1.0,"access":"research"}],"visible_count":1,"limitation":"similarity is a rank signal and does not verify negation, recency or truth"}, what="hidden boundary")

@check("Hidden audit-field check", hidden=True, category="quality", concept="ai.embeddings", feedback="The independent output must keep an explicit evidence or authority limitation, even for valid input.")
def hidden_limitation(s):
    result=s.call("permissioned_semantic_search", *([1.0,0.0],[{"id":"A","embedding":[1.0,0.0],"access":"research"},{"id":"C","embedding":[1.0,0.1],"access":"client:42"}],["research"],2))
    expect.true(isinstance(result, dict), "The result must remain an auditable dictionary.")
    expect.true(any(key in result for key in ("limitations","limitation","stateful_memory","human_owner","explanation")), "Keep the result's interpretation boundary explicit.")
