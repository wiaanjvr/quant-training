from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.query_rewriting")
def primary(s):
    expect.equal(s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research")), {"queries":[{"company":"BRW","query":"BRW operating margin FY2025","period":"FY2025","access":"research"},{"company":"NTH","query":"NTH operating margin FY2025","period":"FY2025","access":"research"}],"rounds":1,"max_hops":2}, what="decompose_query firm case")

@check("The interface is callable", category="quality", concept="rag.query_rewriting")
def interface(s):
    expect.true(callable(s.fn("decompose_query")), "decompose_query must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.query_rewriting")
def deterministic(s):
    expect.equal(s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research")), s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research")), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.query_rewriting")
def malformed(s):
    expect.raises(Exception, s.fn("decompose_query"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.query_rewriting")
def structured(s):
    got=s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research"))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.query_rewriting")
def boundary(s):
    got=s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research"))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.query_rewriting", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("decompose_query", *(["BRW","NTH"],"operating margin","FY2025","research"))
    expect.equal(got, {"queries":[{"company":"BRW","query":"BRW operating margin FY2025","period":"FY2025","access":"research"},{"company":"NTH","query":"NTH operating margin FY2025","period":"FY2025","access":"research"}],"rounds":1,"max_hops":2}, what="hidden boundary result")
