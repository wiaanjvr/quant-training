from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.bm25")
def primary(s):
    expect.equal(s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3)), [{"id":"A","score":0.6666666666666666},{"id":"C","score":0.5},{"id":"B","score":0.3333333333333333}], what="bm25_lite firm case")

@check("The interface is callable", category="quality", concept="rag.bm25")
def interface(s):
    expect.true(callable(s.fn("bm25_lite")), "bm25_lite must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.bm25")
def deterministic(s):
    expect.equal(s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3)), s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.bm25")
def malformed(s):
    expect.raises(Exception, s.fn("bm25_lite"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.bm25")
def structured(s):
    got=s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.bm25")
def boundary(s):
    got=s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.bm25", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("bm25_lite", *("BRW margin",{"A":"BRW margin report","B":"brewery margin report","C":"BRW results"},3))
    expect.equal(got, [{"id":"A","score":0.6666666666666666},{"id":"C","score":0.5},{"id":"B","score":0.3333333333333333}], what="hidden boundary result")
