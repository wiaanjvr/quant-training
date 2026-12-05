from qcheck import check, expect


@check("The evidence summary is exact", concept="ml.return_prediction_limits")
def summary(s):
    got = s.call("d9_b1_part2", [0.70, 0.72, 0.80])
    expect.equal(got["count"], 3, what="count")
    expect.close(got["mean"], 0.74, kind="numerical", what="mean")
    expect.close(got["minimum"], 0.70, kind="numerical", what="minimum")
    expect.close(got["maximum"], 0.80, kind="numerical", what="maximum")
    expect.close(got["baseline_gap"], 0.04, kind="numerical", what="baseline_gap")


@check("The summary rejects unusable evidence", category="edge", concept="ml.return_prediction_limits")
def invalid(s):
    fn = s.fn("d9_b1_part2")
    expect.raises(ValueError, fn, [])


@check("Hidden check", hidden=True, category="quality", concept="ml.return_prediction_limits",
       feedback="The deliverable must include a limitations field that does not present historical performance as future profit.")
def hidden(s):
    got = s.call("d9_b1_part2", [0.5])
    expect.true("future" in got["limitations"].lower(), "The limitations must address future performance.")
