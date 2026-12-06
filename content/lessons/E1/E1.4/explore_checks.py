from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.embeddings")
def e1(s):
    expect.true(s.var("best_name") == "A", "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.embeddings")
def e2(s):
    expect.true(s.var("eligible_names") == ["A"], "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.embeddings")
def e3(s):
    expect.true(s.var("zero_case") is None, "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.embeddings")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
