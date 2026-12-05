from qcheck import check, expect


@check("The recall calculation is exact", concept="rag.chunking_strategies")
def exact(s):
    got=s.call("review_e3_3_rag_chunking_strategies",[2,4,6])
    expect.close(got["mean"],4.0,kind="closed_form",what="mean")
    expect.close(got["minimum"],2.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],6.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="rag.chunking_strategies")
def empty(s):
    expect.raises(ValueError,s.fn("review_e3_3_rag_chunking_strategies"),[])


@check("Invalid input is rejected", category="edge", concept="rag.chunking_strategies")
def invalid(s):
    expect.raises(ValueError,s.fn("review_e3_3_rag_chunking_strategies"),[1,float("nan")])
