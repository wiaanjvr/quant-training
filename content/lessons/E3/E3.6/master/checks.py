from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.bm25")
def primary(s):
    expect.equal(s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1)), {"candidate_ids":["A","B"],"results":[{"id":"A","score":0.03252247488101534}],"rerank_pool":2,"limitations":"reranking cannot recover a document omitted by both candidate searches"}, what="hybrid_pipeline firm case")

@check("The interface is callable", category="quality", concept="rag.bm25")
def interface(s):
    expect.true(callable(s.fn("hybrid_pipeline")), "hybrid_pipeline must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.bm25")
def deterministic(s):
    expect.equal(s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1)), s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.bm25")
def malformed(s):
    expect.raises(Exception, s.fn("hybrid_pipeline"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.bm25")
def structured(s):
    got=s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.bm25")
def boundary(s):
    got=s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.bm25", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1))
    expect.equal(got, {"candidate_ids":["A","B"],"results":[{"id":"A","score":0.03252247488101534}],"rerank_pool":2,"limitations":"reranking cannot recover a document omitted by both candidate searches"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.bm25", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("hybrid_pipeline", *("BRW",{"A":"BRW report","B":"brewery report"},["B","A"],2,1))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
