from qcheck import check, expect

@check("e1", concept="ai.memo_pipeline")
def e1(s):
    expect.equal(s.var("expected"), 'Require the named analyst to own or revise it', what="expected")

@check("e2", concept="ai.fact_checking_drafts")
def e2(s):
    expect.equal(s.var("control_value"), 1, what="control_value")

@check("e3", concept="ai.memo_pipeline")
def e3(s):
    expect.equal(s.var("failure_case"), "A thesis sentence is supported only by the model's reasoning", what="failure_case")
    expect.true(isinstance(s.var("observed"), str) and len(s.var("observed").strip()) >= 4, "Record an explicit safe outcome in observed.")

@check("e4", concept="ai.analyst_in_the_loop")
def e4(s):
    expect.equal(s.var("authority"), "research_support", what="authority")
