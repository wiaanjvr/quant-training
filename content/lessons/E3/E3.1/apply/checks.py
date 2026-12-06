from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.architecture")
def primary(s):
    expect.equal(s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"])), {"rows":[{"query":"BRW margin","retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020},{"query":"Covenant","retrieved_ids":[],"answer_state":"abstain","as_of_year":2020}],"abstentions":1}, what="retrieve_and_label firm case")

@check("The interface is callable", category="quality", concept="rag.architecture")
def interface(s):
    expect.true(callable(s.fn("retrieve_and_label")), "retrieve_and_label must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.architecture")
def deterministic(s):
    expect.equal(s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"])), s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.architecture")
def malformed(s):
    expect.raises(Exception, s.fn("retrieve_and_label"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.architecture")
def structured(s):
    got=s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.architecture")
def boundary(s):
    got=s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.architecture", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("retrieve_and_label", *(["BRW margin","Covenant"],[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"}],2020,["research"]))
    expect.equal(got, {"rows":[{"query":"BRW margin","retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020},{"query":"Covenant","retrieved_ids":[],"answer_state":"abstain","as_of_year":2020}],"abstentions":1}, what="hidden boundary result")
