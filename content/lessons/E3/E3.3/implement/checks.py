from qcheck import check, expect


@check("The summary is exact", concept="rag.chunking_strategies")
def summary(s):
    got=s.call("analyze_e3_3",[1.0,2.0,3.0,4.0])
    expect.equal(got["count"],4,what="count")
    expect.close(got["mean"],2.5,kind="closed_form",what="mean")
    expect.close(got["minimum"],1.0,kind="closed_form",what="minimum")
    expect.close(got["maximum"],4.0,kind="closed_form",what="maximum")


@check("Mixed values are handled", category="numerical", concept="rag.chunking_strategies")
def mixed(s):
    got=s.call("analyze_e3_3",[-4.0,-1.0,3.0])
    expect.close(got["mean"],-2/3,kind="closed_form",what="mean")
    expect.close(got["maximum"],3.0,kind="closed_form",what="maximum")


@check("Empty input is rejected", category="edge", concept="rag.chunking_strategies")
def empty(s):
    expect.raises(ValueError,s.fn("analyze_e3_3"),[])


@check("Hidden check",hidden=True,category="quality",concept="rag.chunking_strategies",
       feedback="Validate finite observations and return the exact mean and range for a constant set of values.")
def hidden(s):
    got=s.call("analyze_e3_3",[10.0,10.0,10.0])
    expect.close(got["mean"],10.0,kind="numerical",what="mean")
    expect.close(got["minimum"],10.0,kind="numerical",what="minimum")
