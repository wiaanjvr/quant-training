from qcheck import check, expect

@check("The recall summary is exact", concept="llm.prompt_caching")
def exact(s):
    got=s.call("review_e2_7",[2,4,6])
    expect.equal(got["count"],3,what="count")
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")
    expect.true(got["reviewed"] is True,"A completed review must set reviewed to True.")

@check("Empty input is rejected", category="edge", concept="llm.prompt_caching")
def empty(s):
    expect.raises(ValueError,s.fn("review_e2_7"),[])

@check("Invalid input is rejected", category="edge", concept="llm.prompt_caching")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e2_7"),[1,float("nan")])

@check("Hidden check", hidden=True, category="quality", concept="llm.prompt_caching", feedback="Revisit the concept and validate observations before returning a complete summary.")
def hidden(s):
    got=s.call("review_e2_7",[5])
    expect.equal(got["count"],1,what="count")
    expect.close(got["mean"],5.0,kind="closed_form",what="mean")
