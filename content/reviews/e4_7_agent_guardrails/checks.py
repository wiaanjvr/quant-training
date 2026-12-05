from qcheck import check, expect


@check("The recall calculation is exact", concept="agent.guardrails")
def exact(s):
    got=s.call("review_e4_7_agent_guardrails",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="agent.guardrails")
def empty(s):
    expect.raises(ValueError,s.fn("review_e4_7_agent_guardrails"),[])


@check("Invalid input is rejected", category="edge", concept="agent.guardrails")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e4_7_agent_guardrails"),[1,float("nan")])
