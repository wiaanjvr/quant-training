from qcheck import check, expect


@check("The recall calculation is exact", concept="agent.tool_design")
def exact(s):
    got=s.call("review_e4_2_agent_tool_design",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="agent.tool_design")
def empty(s):
    expect.raises(ValueError,s.fn("review_e4_2_agent_tool_design"),[])


@check("Invalid input is rejected", category="edge", concept="agent.tool_design")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e4_2_agent_tool_design"),[1,float("nan")])
