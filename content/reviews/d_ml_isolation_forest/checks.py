from qcheck import check, expect


@check("The recall calculation is exact", concept="ml.isolation_forest")
def exact(s):
    got = s.call("review_ml_isolation_forest", [2, 4, 6])
    expect.close(got["mean"], 4.0, kind="closed_form", what="mean")
    expect.close(got["minimum"], 2.0, kind="closed_form", what="minimum")
    expect.close(got["maximum"], 6.0, kind="closed_form", what="maximum")
    expect.true(got["reviewed"] is True, "A completed review must set reviewed to True.")


@check("Empty input is rejected", category="edge", concept="ml.isolation_forest")
def empty(s):
    expect.raises(ValueError, s.fn("review_ml_isolation_forest"), [])


@check("Invalid input is rejected", category="edge", concept="ml.isolation_forest")
def invalid(s):
    expect.raises(ValueError, s.fn("review_ml_isolation_forest"), [1, float("nan")])
