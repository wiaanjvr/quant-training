from qcheck import check, expect

@check("Experiment e1 exposes the mechanism", id="e1", concept="ai.fine_tuning")
def e1(s):
    expect.true(abs(float(s.var("adapter_memory_bytes")) - 5_500_000) < 1e-9, "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e2 exposes the mechanism", id="e2", concept="ai.fine_tuning")
def e2(s):
    expect.true(s.var("method") == "retrieve", "Revisit the experiment prompt and inspect the named value.")

@check("Experiment e3 exposes the mechanism", id="e3", concept="ai.fine_tuning")
def e3(s):
    expect.true(s.var("ship") is False, "Revisit the experiment prompt and inspect the named value.")

@check("The authority boundary is explicit", id="e4", concept="ai.fine_tuning")
def e4(s):
    expect.true(s.var("review_state") == "human_review", "Set review_state to human_review.")
