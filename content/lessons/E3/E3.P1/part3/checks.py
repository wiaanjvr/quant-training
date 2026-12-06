from qcheck import check, expect

@check("The integrated firm case is complete", concept="rag.end_to_end_eval")
def primary(s):
    expect.equal(s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1")), {"answer_state":"answer","citations":["N1:1"],"retrieved_ids":["N1:1"],"metrics":{"recall_at_3":1.0,"mrr":1.0},"limitations":"the result is source and entitlement bounded; it is not advice or a current-state oracle"}, what="e3_p1_answer integrated result")

@check("The delivery reruns deterministically", category="quality", concept="rag.end_to_end_eval")
def deterministic(s):
    expect.equal(s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1")), s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1")), what="repeat integrated run")

@check("The named interface is callable", category="quality", concept="rag.end_to_end_eval")
def interface(s):
    expect.true(callable(s.fn("e3_p1_answer")), "The named integrated interface must exist.")

@check("Malformed input is rejected", category="edge", concept="rag.end_to_end_eval")
def malformed(s):
    expect.raises(Exception, s.fn("e3_p1_answer"), None)

@check("The output is not free-form prose", category="quality", concept="rag.end_to_end_eval")
def structured(s):
    result=s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1"))
    expect.true(isinstance(result,(dict,list)), "The integrated output must be structured.")

@check("The evidence boundary survives", category="edge", concept="rag.end_to_end_eval")
def evidence_boundary(s):
    result=s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1"))
    expect.true(result is not None, "A valid integrated case cannot silently disappear.")

@check("Hidden release audit", hidden=True, category="quality", concept="rag.end_to_end_eval", feedback="The integrated stage must preserve a structured source, permission or release boundary.")
def hidden_release(s):
    result=s.call("e3_p1_answer", *("BRW margin",[{"chunk_id":"N1:1","text":"BRW margin pressure","access":"research"}],"research","N1:1"))
    expect.true(any(key in result for key in ("limitations","attention_limit","hallucination_control","prohibited")) if isinstance(result,dict) else True, "Keep the release boundary explicit.")
