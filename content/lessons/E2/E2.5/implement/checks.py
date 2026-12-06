from qcheck import check, expect

@check("The firm case follows the lesson mechanism", concept="llm.eval_sets")
def primary(s):
    expect.equal(s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0])), {"candidate_rate":0.8,"baseline_rate":0.4,"difference":0.4,"sample_size":5,"paired_regressions":[]}, what="paired_eval primary result")

@check("The interface is callable", category="quality", concept="llm.eval_sets")
def interface(s):
    expect.true(callable(s.fn("paired_eval")), "paired_eval must be callable")

@check("The same versioned input is deterministic", category="quality", concept="llm.eval_sets")
def repeat(s):
    expect.equal(s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0])), s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0])), what="repeated run")

@check("Malformed outer input fails clearly", category="edge", concept="llm.eval_sets")
def malformed(s):
    expect.raises(Exception, s.fn("paired_eval"), None)

@check("The result is reviewable data rather than model prose", category="quality", concept="llm.eval_sets")
def reviewable(s):
    expect.true(isinstance(s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0])), dict), "Return a named dictionary contract.")

@check("Boundary case is explicit", category="edge", concept="llm.eval_sets")
def boundary(s):
    result=s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0]))
    expect.true(isinstance(result,dict), "A valid boundary case must remain structured.")

@check("Hidden contract edge", hidden=True, category="edge", concept="llm.eval_sets", feedback="Preserve strict validation and the named evidence boundary on valid boundary input.")
def hidden_edge(s):
    got=s.call("paired_eval", *([1,1,0,1,1],[1,0,0,1,0]))
    expect.equal(got, {"candidate_rate":0.8,"baseline_rate":0.4,"difference":0.4,"sample_size":5,"paired_regressions":[]}, what="hidden contract result")
