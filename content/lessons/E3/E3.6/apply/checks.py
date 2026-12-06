from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.bm25")
def primary(s):
    expect.equal(s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60)), [{"id":"BRW-1","score":0.03252247488101534},{"id":"BRW-2","score":0.03252247488101534}], what="hybrid_fuse firm case")

@check("The interface is callable", category="quality", concept="rag.bm25")
def interface(s):
    expect.true(callable(s.fn("hybrid_fuse")), "hybrid_fuse must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.bm25")
def deterministic(s):
    expect.equal(s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60)), s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.bm25")
def malformed(s):
    expect.raises(Exception, s.fn("hybrid_fuse"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.bm25")
def structured(s):
    got=s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.bm25")
def boundary(s):
    got=s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.bm25", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("hybrid_fuse", *(["BRW-1","BRW-2"],["BRW-2","BRW-1"],60))
    expect.equal(got, [{"id":"BRW-1","score":0.03252247488101534},{"id":"BRW-2","score":0.03252247488101534}], what="hidden boundary result")
