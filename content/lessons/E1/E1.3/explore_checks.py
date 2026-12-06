from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.nlp_tasks")
def e1(s):
    expect.true(abs(float(s.var("input_token_cost")) - len(s.var("tokens")) * 0.004 / 1000) < 1e-12, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.nlp_tasks")
def e2(s):
    expect.true(s.var("structured_value") == 1204881, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.nlp_tasks")
def e3(s):
    expect.true(len(s.var("pieces")) == 6, "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.nlp_tasks")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
