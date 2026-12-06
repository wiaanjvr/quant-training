from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.architecture")
def primary(s):
    expect.equal(s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"])), {"rows":[{"query":"BRW margin","retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020}],"abstentions":0,"missing_questions":[],"trace_complete":True,"limitations":"retrieval evidence is source-bounded and is not autonomous advice"}, what="audit_rag_run firm case")

@check("The interface is callable", category="quality", concept="rag.architecture")
def interface(s):
    expect.true(callable(s.fn("audit_rag_run")), "audit_rag_run must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.architecture")
def deterministic(s):
    expect.equal(s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"])), s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.architecture")
def malformed(s):
    expect.raises(Exception, s.fn("audit_rag_run"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.architecture")
def structured(s):
    got=s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.architecture")
def boundary(s):
    got=s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.architecture", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"]))
    expect.equal(got, {"rows":[{"query":"BRW margin","retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020}],"abstentions":0,"missing_questions":[],"trace_complete":True,"limitations":"retrieval evidence is source-bounded and is not autonomous advice"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.architecture", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("audit_rag_run", *(["BRW margin"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"],["BRW margin"]))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
