from qcheck import check, expect


@check("The evidence summary is exact", concept="agent.trajectory_eval")
def summary(s):
    got=s.call("e4_b1_part1",[0.70,0.72,0.80])
    expect.equal(got["count"],3,what="count")
    expect.close(got["mean"],0.74,kind="numerical",what="mean")
    expect.close(got["minimum"],0.70,kind="numerical",what="minimum")
    expect.close(got["maximum"],0.80,kind="numerical",what="maximum")
    expect.close(got["baseline_gap"],0.04,kind="numerical",what="baseline_gap")


@check("The summary rejects unusable evidence", category="edge", concept="agent.trajectory_eval")
def invalid(s):
    expect.raises(ValueError,s.fn("e4_b1_part1"),[])


@check("Invalid numerical evidence is rejected", category="edge", concept="agent.trajectory_eval")
def nan(s):
    expect.raises(ValueError,s.fn("e4_b1_part1"),[float("nan")])


@check("Hidden check",hidden=True,category="quality",concept="agent.trajectory_eval",
       feedback="The deliverable must include a limitations field that does not present historical performance as future profit.")
def hidden(s):
    got=s.call("e4_b1_part1",[0.5])
    expect.true("future" in got["limitations"].lower(),"The limitations must address future performance.")
