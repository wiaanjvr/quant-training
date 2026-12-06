from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.chunking_strategies")
def primary(s):
    expect.equal(s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100)), {"chunks":[{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],"metadata_complete":True,"over_budget_ids":[],"valid":True,"limitations":"chunk boundaries are chosen from retrieval and generation evidence, not size alone"}, what="audit_chunks firm case")

@check("The interface is callable", category="quality", concept="rag.chunking_strategies")
def interface(s):
    expect.true(callable(s.fn("audit_chunks")), "audit_chunks must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.chunking_strategies")
def deterministic(s):
    expect.equal(s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100)), s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.chunking_strategies")
def malformed(s):
    expect.raises(Exception, s.fn("audit_chunks"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.chunking_strategies")
def structured(s):
    got=s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.chunking_strategies")
def boundary(s):
    got=s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.chunking_strategies", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100))
    expect.equal(got, {"chunks":[{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],"metadata_complete":True,"over_budget_ids":[],"valid":True,"limitations":"chunk boundaries are chosen from retrieval and generation evidence, not size alone"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.chunking_strategies", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("audit_chunks", *([{"id":"N14:1","header":"N14|2025","text":"x","tokens":1}],["id","header","text","tokens"],100))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
