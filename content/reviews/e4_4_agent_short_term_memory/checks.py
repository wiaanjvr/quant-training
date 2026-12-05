from qcheck import check, expect


@check("The recall calculation is exact", concept="agent.short_term_memory")
def exact(s):
    got=s.call("review_e4_4_agent_short_term_memory",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="agent.short_term_memory")
def empty(s):
    expect.raises(ValueError,s.fn("review_e4_4_agent_short_term_memory"),[])


@check("Invalid input is rejected", category="edge", concept="agent.short_term_memory")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e4_4_agent_short_term_memory"),[1,float("nan")])
