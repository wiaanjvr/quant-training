from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.context_window")
def e1(s):
    expect.true(s.var("omitted_ids") == ["accounts"], "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.context_window")
def e2(s):
    expect.true(s.var("output_reserve") == 400, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.context_window")
def e3(s):
    expect.true(s.var("retrieved_ids") == ["accounts"], "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.context_window")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
