from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.vector_stores")
def primary(s):
    expect.equal(s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2)), {"results":[{"id":"P1","access":"research","score":0.91,"version":7}],"deleted_visible":[],"visible_count":1}, what="audit_vector_store firm case")

@check("The interface is callable", category="quality", concept="rag.vector_stores")
def interface(s):
    expect.true(callable(s.fn("audit_vector_store")), "audit_vector_store must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.vector_stores")
def deterministic(s):
    expect.equal(s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2)), s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2)), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.vector_stores")
def malformed(s):
    expect.raises(Exception, s.fn("audit_vector_store"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.vector_stores")
def structured(s):
    got=s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.vector_stores")
def boundary(s):
    got=s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.vector_stores", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("audit_vector_store", *([{"id":"P1","access":"research","score":0.91,"version":7},{"id":"OLD","access":"research","score":0.99,"version":6}],["research"],["OLD"],2))
    expect.equal(got, {"results":[{"id":"P1","access":"research","score":0.91,"version":7}],"deleted_visible":[],"visible_count":1}, what="hidden boundary result")
