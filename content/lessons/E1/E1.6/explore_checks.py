from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.llm_pretraining")
def e1(s):
    expect.true(len(s.var("high_temperature_probs")) == 3 and max(s.var("high_temperature_probs")) - min(s.var("high_temperature_probs")) < 0.7, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.llm_pretraining")
def e2(s):
    expect.true(s.var("verified") is False, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.llm_pretraining")
def e3(s):
    expect.true(set(s.var("controls")) == {"citations", "tools", "abstention"}, "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.llm_pretraining")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
