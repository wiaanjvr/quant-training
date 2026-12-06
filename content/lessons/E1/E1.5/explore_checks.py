from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.attention")
def e1(s):
    expect.true(abs(float(s.var("weight_sum")) - 1.0) < 1e-12, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.attention")
def e2(s):
    expect.true(s.var("position_tokens") == [0, 1, 2] and s.var("reversed_positions") == [2, 1, 0], "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.attention")
def e3(s):
    expect.true(s.var("not_explanation") == "attention weights are not a citation", "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.attention")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
