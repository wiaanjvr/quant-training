from qcheck import check, expect

@check("Held-out accuracy is exact", concept="llm.eval_sets")
def primary(s):
    got=s.call("e2_boss_eval",["A","B","C"],["A","B","C"],2026)
    expect.equal(got["count"],3,what="count")
    expect.close(got["accuracy"],1.0,kind="numerical",what="accuracy")

@check("Unequal evidence lengths are rejected", category="edge", concept="llm.eval_sets")
def invalid(s):
    expect.raises(ValueError,s.fn("e2_boss_eval"),["A"],[],2026)

@check("The interval is clipped and complete", category="quality", concept="llm.eval_statistics")
def interval(s):
    got=s.call("e2_boss_eval",["A","B"],["A","A"],7)
    expect.true(0<=got["lower"]<=got["accuracy"]<=got["upper"]<=1,"The interval should be clipped and ordered.")

@check("Hidden check", hidden=True, category="correctness", concept="llm.eval_sets", feedback="Calculate exact paired accuracy and return the sample size and seed.")
def hidden_one(s):
    got=s.call("e2_boss_eval",["A","A"],["A","B"],9)
    expect.close(got["accuracy"],0.5,kind="numerical",what="accuracy")

@check("Hidden edge check", hidden=True, category="edge", concept="llm.eval_statistics", feedback="Reject non-positive seeds and preserve uncertainty boundaries.")
def hidden_two(s):
    expect.raises(ValueError,s.fn("e2_boss_eval"),["A"],["A"],0)
