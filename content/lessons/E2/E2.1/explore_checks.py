from qcheck import check, expect

@check("Experiment e1 exposes the control", id="e1", concept="llm.prompt_structure")
def e1(s):
    expect.true(set(s.var("required_fields")) == {"role", "context", "task", "constraints", "format"}, "Complete the named experiment and inspect the resulting value.")

@check("Experiment e2 exposes the control", id="e2", concept="llm.prompt_structure")
def e2(s):
    expect.true(s.var("baseline_runs") == ["v1", "v1", "v1"], "Complete the named experiment and inspect the resulting value.")

@check("Experiment e3 exposes the control", id="e3", concept="llm.prompt_structure")
def e3(s):
    expect.true(s.var("authority") == "research_support", "Complete the named experiment and inspect the resulting value.")

@check("A human owner is named", id="e4", concept="llm.prompt_structure")
def e4(s):
    expect.true(s.var("review_owner") == "authorised_analyst", "Set review_owner to authorised_analyst.")
