from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.retrieval_metrics")
def primary(s):
    expect.equal(s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4)), {"recall":0.6666666666666666,"found_ids":["A","B"],"relevant_count":3,"k":4}, what="recall_at_k firm case")

@check("The interface is callable", category="quality", concept="rag.retrieval_metrics")
def interface(s):
    expect.true(callable(s.fn("recall_at_k")), "recall_at_k must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.retrieval_metrics")
def deterministic(s):
    expect.equal(s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4)), s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.retrieval_metrics")
def malformed(s):
    expect.raises(Exception, s.fn("recall_at_k"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.retrieval_metrics")
def structured(s):
    got=s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.retrieval_metrics")
def boundary(s):
    got=s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.retrieval_metrics", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("recall_at_k", *(["B","X","A","Y"],["A","B","C"],4))
    expect.equal(got, {"recall":0.6666666666666666,"found_ids":["A","B"],"relevant_count":3,"k":4}, what="hidden boundary result")
