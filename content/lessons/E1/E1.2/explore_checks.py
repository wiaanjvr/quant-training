from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.neural_networks")
def e1(s):
    expect.true(abs(float(s.var("probability")) - 0.8021838885585818) < 1e-6, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.neural_networks")
def e2(s):
    expect.true(abs(float(s.var("gradient")) - 2.4) < 1e-9, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.neural_networks")
def e3(s):
    expect.true(float(s.var("baseline_score")) == 0.0, "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.neural_networks")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
