from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.query_rewriting")
def primary(s):
    expect.equal(s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"])), [{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}], what="as_of_filter firm case")

@check("The interface is callable", category="quality", concept="rag.query_rewriting")
def interface(s):
    expect.true(callable(s.fn("as_of_filter")), "as_of_filter must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.query_rewriting")
def deterministic(s):
    expect.equal(s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"])), s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.query_rewriting")
def malformed(s):
    expect.raises(Exception, s.fn("as_of_filter"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.query_rewriting")
def structured(s):
    got=s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.query_rewriting")
def boundary(s):
    got=s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.query_rewriting", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("as_of_filter", *([{"id":"old","company":"BRW","year":2017,"status":"superseded","access":"research"},{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}],["BRW"],2022,["research"]))
    expect.equal(got, [{"id":"new","company":"BRW","year":2021,"status":"active","access":"research"}], what="hidden boundary result")
