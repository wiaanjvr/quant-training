from qcheck import check, expect

@check("Experiment e1 exposes the control", id="e1", concept="llm.model_selection")
def e1(s):
    expect.true(s.var("selected") == "compact", "Complete the named experiment and inspect the resulting value.")

@check("Experiment e2 exposes the control", id="e2", concept="llm.model_selection")
def e2(s):
    expect.true(s.var("fallback") == "balanced", "Complete the named experiment and inspect the resulting value.")

@check("Experiment e3 exposes the control", id="e3", concept="llm.model_selection")
def e3(s):
    expect.true(s.var("authority") == "draft_only", "Complete the named experiment and inspect the resulting value.")

@check("A human owner is named", id="e4", concept="llm.model_selection")
def e4(s):
    expect.true(s.var("review_owner") == "authorised_analyst", "Set review_owner to authorised_analyst.")
