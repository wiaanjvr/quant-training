from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.eval_sets")
def primary(s):
    expect.equal(s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0)), {"candidate_rate":1.0,"baseline_rate":0.0,"difference":1.0,"sample_size":2,"paired_regressions":[],"slice_scores":{"currency":1.0,"fees":1.0},"passes":True,"limitations":"this held-out sample does not establish future production performance","model_grader":"not used for exact fields"}, what="evaluation_decision primary result")

@check("The interface is callable", category="quality", concept="llm.eval_sets")
def interface(s):
    expect.true(callable(s.fn("evaluation_decision")), "evaluation_decision must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.eval_sets")
def repeat(s):
    expect.equal(s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0)), s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0)), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.eval_sets")
def malformed(s):
    expect.raises(Exception, s.fn("evaluation_decision"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.eval_sets")
def reviewable(s):
    expect.true(isinstance(s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0)), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.eval_sets")
def boundary(s):
    result=s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.eval_sets", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0))
    expect.equal(got, {"candidate_rate":1.0,"baseline_rate":0.0,"difference":1.0,"sample_size":2,"paired_regressions":[],"slice_scores":{"currency":1.0,"fees":1.0},"passes":True,"limitations":"this held-out sample does not establish future production performance","model_grader":"not used for exact fields"}, what="hidden contract result")

@check("Hidden audit interpretation", hidden=True, category="quality", concept="llm.eval_sets", feedback="Keep the operational limitation explicit rather than presenting an engineering result as authority.")
def hidden_limit(s):
    got=s.call("evaluation_decision", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":1,"baseline":0,"slice":"fees"}],["currency","fees"],0.5,0))
    expect.true(isinstance(got,dict) and "limitations" in got, "The audit result needs an explicit limitations field.")
