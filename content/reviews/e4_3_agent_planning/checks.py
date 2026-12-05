from qcheck import check, expect


@check("The recall calculation is exact", concept="agent.planning")
def exact(s):
    got=s.call("review_e4_3_agent_planning",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="agent.planning")
def empty(s):
    expect.raises(ValueError,s.fn("review_e4_3_agent_planning"),[])


@check("Invalid input is rejected", category="edge", concept="agent.planning")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e4_3_agent_planning"),[1,float("nan")])
