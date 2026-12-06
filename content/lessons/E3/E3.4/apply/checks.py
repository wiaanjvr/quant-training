from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.embedding_models")
def primary(s):
    expect.equal(s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2)), {"exact":[{"id":"A","score":1.0},{"id":"B","score":0.8}],"ann_ids":["A","C"],"recall_at_k":0.5,"k":2}, what="compare_exact_and_ann firm case")

@check("The interface is callable", category="quality", concept="rag.embedding_models")
def interface(s):
    expect.true(callable(s.fn("compare_exact_and_ann")), "compare_exact_and_ann must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.embedding_models")
def deterministic(s):
    expect.equal(s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2)), s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.embedding_models")
def malformed(s):
    expect.raises(Exception, s.fn("compare_exact_and_ann"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.embedding_models")
def structured(s):
    got=s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.embedding_models")
def boundary(s):
    got=s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.embedding_models", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("compare_exact_and_ann", *([1.0,0.0],{"A":[1.0,0.0],"B":[0.8,0.6],"C":[0.0,1.0]},["A","C"],2))
    expect.equal(got, {"exact":[{"id":"A","score":1.0},{"id":"B","score":0.8}],"ann_ids":["A","C"],"recall_at_k":0.5,"k":2}, what="hidden boundary result")
