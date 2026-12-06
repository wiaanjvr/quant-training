from qcheck import check, expect

@check("The firm retrieval case is correct", concept="rag.architecture")
def primary(s):
    expect.equal(s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"])), {"retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020}, what="rag_trace firm case")

@check("The interface is callable", category="quality", concept="rag.architecture")
def interface(s):
    expect.true(callable(s.fn("rag_trace")), "rag_trace must be callable")

@check("Identical evidence and configuration rerun deterministically", category="quality", concept="rag.architecture")
def deterministic(s):
    expect.equal(s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"])), s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"])), what="repeat result")

@check("Malformed input is not guessed into an answer", category="edge", concept="rag.architecture")
def malformed(s):
    expect.raises(Exception, s.fn("rag_trace"), "malformed")

@check("The output remains structured audit data", category="quality", concept="rag.architecture")
def structured(s):
    got=s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"]))
    expect.true(isinstance(got, (dict,list)), "Return structured records for review.")

@check("A documented metric, source, citation or permission boundary remains explicit", category="edge", concept="rag.architecture")
def boundary(s):
    got=s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"]))
    expect.true(got is not None, "The valid boundary case must not collapse to an absent result.")

@check("Hidden retrieval boundary", hidden=True, category="edge", concept="rag.architecture", feedback="Check the evidence boundary with the same metadata, rank, citation or permission contract implied by the brief.")
def hidden_boundary(s):
    got=s.call("rag_trace", *("BRW margin",[{"id":"N19","text":"BRW margin was cyclical","year":2019,"access":"research"},{"id":"N21","text":"BRW thesis withdrawn","year":2021,"access":"research"}],2020,["research"]))
    expect.equal(got, {"retrieved_ids":["N19"],"answer_state":"grounded","as_of_year":2020}, what="hidden boundary result")
