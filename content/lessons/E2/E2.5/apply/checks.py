from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.eval_sets")
def primary(s):
    expect.equal(s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"])), {"candidate_rate":0.5,"baseline_rate":0.5,"difference":0.0,"sample_size":2,"paired_regressions":[1],"slice_scores":{"currency":1.0,"fees":0.0}}, what="evaluate_task_set primary result")

@check("The interface is callable", category="quality", concept="llm.eval_sets")
def interface(s):
    expect.true(callable(s.fn("evaluate_task_set")), "evaluate_task_set must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.eval_sets")
def repeat(s):
    expect.equal(s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"])), s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"])), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.eval_sets")
def malformed(s):
    expect.raises(Exception, s.fn("evaluate_task_set"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.eval_sets")
def reviewable(s):
    expect.true(isinstance(s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"])), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.eval_sets")
def boundary(s):
    result=s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"]))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.eval_sets", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("evaluate_task_set", *([{"candidate":1,"baseline":0,"slice":"currency"},{"candidate":0,"baseline":1,"slice":"fees"}],["currency","fees"]))
    expect.equal(got, {"candidate_rate":0.5,"baseline_rate":0.5,"difference":0.0,"sample_size":2,"paired_regressions":[1],"slice_scores":{"currency":1.0,"fees":0.0}}, what="hidden contract result")
