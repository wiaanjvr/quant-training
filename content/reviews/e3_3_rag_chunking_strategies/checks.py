from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.chunking_strategies")
def primary(s):
    expect.equal(s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4)), [{"id":"N14:1","header":"N14|2025-04-10|research","text":"Revenue GBP 12m","tokens":4}], what="chunk_document firm case")

@check("The interface is callable", category="quality", concept="rag.chunking_strategies")
def interface(s):
    expect.true(callable(s.fn("chunk_document")), "chunk_document must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.chunking_strategies")
def deterministic(s):
    expect.equal(s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4)), s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.chunking_strategies")
def malformed(s):
    expect.raises(Exception, s.fn("chunk_document"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.chunking_strategies")
def structured(s):
    got=s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.chunking_strategies")
def boundary(s):
    got=s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.chunking_strategies", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("chunk_document", *("N14","2025-04-10","research",[{"text":"Revenue","tokens":2},{"text":"GBP 12m","tokens":2}],4))
    expect.equal(got, [{"id":"N14:1","header":"N14|2025-04-10|research","text":"Revenue GBP 12m","tokens":4}], what="hidden boundary result")
