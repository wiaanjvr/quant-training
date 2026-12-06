from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.retrieval_metrics")
def primary(s):
    expect.equal(s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1})), {"recall_at_k":1.0,"mrr":1.0,"ndcg":0.8254499218587348,"k":4}, what="retrieval_metrics firm case")

@check("The interface is callable", category="quality", concept="rag.retrieval_metrics")
def interface(s):
    expect.true(callable(s.fn("retrieval_metrics")), "retrieval_metrics must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.retrieval_metrics")
def deterministic(s):
    expect.equal(s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1})), s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1})), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.retrieval_metrics")
def malformed(s):
    expect.raises(Exception, s.fn("retrieval_metrics"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.retrieval_metrics")
def structured(s):
    got=s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1}))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.retrieval_metrics")
def boundary(s):
    got=s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1}))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.retrieval_metrics", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("retrieval_metrics", *(["B","X","A","C"],{"A":3,"B":2,"C":1}))
    expect.equal(got, {"recall_at_k":1.0,"mrr":1.0,"ndcg":0.8254499218587348,"k":4}, what="hidden boundary result")
