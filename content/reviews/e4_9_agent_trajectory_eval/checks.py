from qcheck import check, expect


@check("The recall calculation is exact", concept="agent.trajectory_eval")
def exact(s):
    got=s.call("review_e4_9_agent_trajectory_eval",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="agent.trajectory_eval")
def empty(s):
    expect.raises(ValueError,s.fn("review_e4_9_agent_trajectory_eval"),[])


@check("Invalid input is rejected", category="edge", concept="agent.trajectory_eval")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e4_9_agent_trajectory_eval"),[1,float("nan")])
