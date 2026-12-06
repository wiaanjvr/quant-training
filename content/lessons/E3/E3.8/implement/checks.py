from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.context_assembly")
def primary(s):
    expect.equal(s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2)), {"chunks":[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"used_tokens":4,"remaining":4,"output_reserve":2}, what="assemble_context firm case")

@check("The interface is callable", category="quality", concept="rag.context_assembly")
def interface(s):
    expect.true(callable(s.fn("assemble_context")), "assemble_context must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.context_assembly")
def deterministic(s):
    expect.equal(s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2)), s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.context_assembly")
def malformed(s):
    expect.raises(Exception, s.fn("assemble_context"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.context_assembly")
def structured(s):
    got=s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.context_assembly")
def boundary(s):
    got=s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.context_assembly", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("assemble_context", *([{"id":"A","text":"Revenue GBP 128m","tokens":4},{"id":"B","text":"Revenue GBP 128m","tokens":4}],10,2))
    expect.equal(got, {"chunks":[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"used_tokens":4,"remaining":4,"output_reserve":2}, what="hidden boundary result")
