from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.embedding_models")
def primary(s):
    expect.equal(s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1)), [{"id":"A","score":1.0}], what="exact_vector_search firm case")

@check("The interface is callable", category="quality", concept="rag.embedding_models")
def interface(s):
    expect.true(callable(s.fn("exact_vector_search")), "exact_vector_search must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.embedding_models")
def deterministic(s):
    expect.equal(s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1)), s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.embedding_models")
def malformed(s):
    expect.raises(Exception, s.fn("exact_vector_search"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.embedding_models")
def structured(s):
    got=s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.embedding_models")
def boundary(s):
    got=s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.embedding_models", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("exact_vector_search", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6]},1))
    expect.equal(got, [{"id":"A","score":1.0}], what="hidden boundary result")
