from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.context_assembly")
def primary(s):
    expect.equal(s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2)), {"chunks":[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"used_tokens":4,"remaining":4,"output_reserve":2,"cited_ids":["A"],"invalid_ids":[],"valid":True,"answer_state":"answer","limitations":"citation ID validity does not replace source review and temporal correctness"}, what="finalise_grounded_answer firm case")

@check("The interface is callable", category="quality", concept="rag.context_assembly")
def interface(s):
    expect.true(callable(s.fn("finalise_grounded_answer")), "finalise_grounded_answer must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.context_assembly")
def deterministic(s):
    expect.equal(s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2)), s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.context_assembly")
def malformed(s):
    expect.raises(Exception, s.fn("finalise_grounded_answer"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.context_assembly")
def structured(s):
    got=s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.context_assembly")
def boundary(s):
    got=s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.context_assembly", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2))
    expect.equal(got, {"chunks":[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"used_tokens":4,"remaining":4,"output_reserve":2,"cited_ids":["A"],"invalid_ids":[],"valid":True,"answer_state":"answer","limitations":"citation ID validity does not replace source review and temporal correctness"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.context_assembly", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("finalise_grounded_answer", *("Revenue was GBP 128m [A].",[{"id":"A","text":"Revenue GBP 128m","tokens":4}],"GBP 128m",10,2))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
