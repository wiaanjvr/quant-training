from qcheck import check, expect

@check("Experiment e1 exposes the control", id="e1", concept="llm.system_prompts")
def e1(s):
    expect.true(s.var("allowed_task") == "draft evidence comparison", "Complete the named experiment and inspect the resulting value.")

@check("Experiment e2 exposes the control", id="e2", concept="llm.system_prompts")
def e2(s):
    expect.true("trade_execution" in s.var("forbidden_actions"), "Complete the named experiment and inspect the resulting value.")

@check("Experiment e3 exposes the control", id="e3", concept="llm.system_prompts")
def e3(s):
    expect.true(s.var("escalation") == "authorised_human", "Complete the named experiment and inspect the resulting value.")

@check("A human owner is named", id="e4", concept="llm.system_prompts")
def e4(s):
    expect.true(s.var("review_owner") == "authorised_analyst", "Set review_owner to authorised_analyst.")
