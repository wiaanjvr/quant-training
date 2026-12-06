from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.vector_stores")
def primary(s):
    expect.equal(s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7)), {"old_visible_count":0,"new_visible_count":1,"active_version":7,"safe":True,"limitations":"vector, raw and cache copies must all honour deletion and entitlements"}, what="verify_index_transition firm case")

@check("The interface is callable", category="quality", concept="rag.vector_stores")
def interface(s):
    expect.true(callable(s.fn("verify_index_transition")), "verify_index_transition must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.vector_stores")
def deterministic(s):
    expect.equal(s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7)), s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.vector_stores")
def malformed(s):
    expect.raises(Exception, s.fn("verify_index_transition"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.vector_stores")
def structured(s):
    got=s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.vector_stores")
def boundary(s):
    got=s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.vector_stores", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7))
    expect.equal(got, {"old_visible_count":0,"new_visible_count":1,"active_version":7,"safe":True,"limitations":"vector, raw and cache copies must all honour deletion and entitlements"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.vector_stores", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("verify_index_transition", *([{"id":"OLD","access":"research","score":0.9,"version":6}],[{"id":"NEW","access":"research","score":0.8,"version":7}],["research"],["OLD"],7))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
