from qcheck import check, expect

@check("A candidate can beat a baseline", concept="ai.llm_pretraining")
def beats(s):
    got=s.call("apply_e1_6",0.79,0.72)
    expect.true(got["beats_baseline"], "The candidate should beat the baseline.")
    expect.close(got["difference"],0.07,kind="numerical",what="difference")

@check("A tie does not beat baseline", category="edge", concept="ai.llm_pretraining")
def tie(s):
    got=s.call("apply_e1_6",0.72,0.72)
    expect.true(not got["beats_baseline"], "A tie is not a win.")

@check("Invalid scores are rejected", category="edge", concept="ai.llm_pretraining")
def invalid(s):
    expect.raises(ValueError,s.fn("apply_e1_6"),-0.1,0.7)

@check("Hidden check", hidden=True, category="correctness", concept="ai.llm_pretraining", feedback="Return candidate, baseline, difference and a strict beats_baseline comparison.")
def hidden(s):
    got=s.call("apply_e1_6",0.68,0.72)
    expect.true(not got["beats_baseline"], "A weaker candidate must not beat baseline.")
