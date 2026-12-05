from qcheck import check, expect

@check("A candidate can beat a baseline", concept="llm.tool_definitions")
def beats(s):
    got=s.call("apply_e2_4",0.79,0.72)
    expect.true(got["beats_baseline"], "The candidate should beat the baseline.")
    expect.close(got["difference"],0.07,kind="numerical",what="difference")

@check("A tie does not beat baseline", category="edge", concept="llm.tool_definitions")
def tie(s):
    got=s.call("apply_e2_4",0.72,0.72)
    expect.true(not got["beats_baseline"], "A tie is not a win.")

@check("Invalid scores are rejected", category="edge", concept="llm.tool_definitions")
def invalid(s):
    expect.raises(ValueError,s.fn("apply_e2_4"),-0.1,0.7)

@check("Hidden check", hidden=True, category="correctness", concept="llm.tool_definitions", feedback="Return candidate, baseline, difference and a strict beats_baseline comparison.")
def hidden(s):
    got=s.call("apply_e2_4",0.68,0.72)
    expect.true(not got["beats_baseline"], "A weaker candidate must not beat baseline.")
