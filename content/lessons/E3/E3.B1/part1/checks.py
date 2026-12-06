from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.end_to_end_eval")
def primary(s):
    expect.equal(s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2)), [{"id":"N1:1","text":"BRW margin","date":"2025","access":"research"},{"id":"N1:2","text":"pressure rose","date":"2025","access":"research"}], what="e3_boss_ingest_chunks integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.end_to_end_eval")
def deterministic(s):
    expect.equal(s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2)), s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2)), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.end_to_end_eval")
def interface(s):
    expect.true(callable(s.fn("e3_boss_ingest_chunks")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.end_to_end_eval")
def malformed(s):
    expect.raises(Exception, s.fn("e3_boss_ingest_chunks"), None)

@check("The output is not free-form prose", category="quality", concept="rag.end_to_end_eval")
def structured(s):
    result=s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.end_to_end_eval")
def evidence_boundary(s):
    result=s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.end_to_end_eval", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_boss_ingest_chunks", *([{"id":"N1","text":"BRW margin pressure rose","date":"2025","access":"research"}],2))
    expect.true(isinstance(result,(dict,list)), "Keep the stage structured.")
