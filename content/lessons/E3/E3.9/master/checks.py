from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.query_rewriting")
def primary(s):
    expect.equal(s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"])), {"queries":[{"company":"BRW","query":"BRW operating margin FY2025","period":"FY2025","access":"research"},{"company":"NTH","query":"NTH operating margin FY2025","period":"FY2025","access":"research"}],"rounds":1,"max_hops":2,"retrieved":[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],"missing_companies":[],"answer_state":"answer","limitations":"each retrieval hop can omit or distort evidence; all constraints must be replayed"}, what="multi_hop_compare firm case")

@check("The interface is callable", category="quality", concept="rag.query_rewriting")
def interface(s):
    expect.true(callable(s.fn("multi_hop_compare")), "multi_hop_compare must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.query_rewriting")
def deterministic(s):
    expect.equal(s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"])), s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.query_rewriting")
def malformed(s):
    expect.raises(Exception, s.fn("multi_hop_compare"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.query_rewriting")
def structured(s):
    got=s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.query_rewriting")
def boundary(s):
    got=s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.query_rewriting", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"]))
    expect.equal(got, {"queries":[{"company":"BRW","query":"BRW operating margin FY2025","period":"FY2025","access":"research"},{"company":"NTH","query":"NTH operating margin FY2025","period":"FY2025","access":"research"}],"rounds":1,"max_hops":2,"retrieved":[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],"missing_companies":[],"answer_state":"answer","limitations":"each retrieval hop can omit or distort evidence; all constraints must be replayed"}, what="hidden boundary result")

@check("Hidden failure-handling audit", hidden=True, category="quality", concept="rag.query_rewriting", feedback="An open RAG design must preserve an explicit limitation or abstention state.")
def hidden_failure_state(s):
    got=s.call("multi_hop_compare", *(["BRW","NTH"],"operating margin","FY2025",2025,[{"id":"b","company":"BRW","year":2025,"status":"active","access":"research"},{"id":"n","company":"NTH","year":2025,"status":"active","access":"research"}],["research"]))
    expect.true(isinstance(got,dict) and ("limitations" in got or "answer_state" in got), "Preserve the evidence boundary in the returned state.")
