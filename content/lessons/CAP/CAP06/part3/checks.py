from qcheck import check, expect


@check("The project evidence is exact", concept="ml.baselines")
def evidence(s):
    got = s.call("cap06_part3", [0.70, 0.74, 0.80])
    expect.equal(got["count"], 3, what="count")
    expect.close(got["mean"], 0.7466666666666667, kind="numerical", what="mean")
    expect.close(got["baseline_gap"], 0.0466666666666667, kind="numerical", what="baseline_gap")


@check("The project rejects bad evidence", category="edge", concept="ml.baselines")
def invalid(s):
    expect.raises(ValueError, s.fn("cap06_part3"), [])


@check("Hidden check", hidden=True, category="quality", concept="ml.monitoring_plan",
       feedback="The limitations must state that a historical score is not a promise of future performance.")
def limitations(s):
    got = s.call("cap06_part3", [0.72])
    expect.true("future" in got["limitations"].lower(), "The capstone must include future-performance limitations.")
