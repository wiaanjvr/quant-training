from qcheck import check, expect

@check("Experiment e1 exposes the control", id="e1", concept="llm.token_costs")
def e1(s):
    expect.true(abs(float(s.var("total_cost")) - 13.2) < 1e-9, "Complete the named experiment and inspect the resulting value.")

@check("Experiment e2 exposes the control", id="e2", concept="llm.token_costs")
def e2(s):
    expect.true(s.var("output_reserve") == 300, "Complete the named experiment and inspect the resulting value.")

@check("Experiment e3 exposes the control", id="e3", concept="llm.token_costs")
def e3(s):
    expect.true(s.var("max_concurrency") == 8, "Complete the named experiment and inspect the resulting value.")

@check("A human owner is named", id="e4", concept="llm.token_costs")
def e4(s):
    expect.true(s.var("review_owner") == "authorised_analyst", "Set review_owner to authorised_analyst.")
