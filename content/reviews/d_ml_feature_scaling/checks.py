from qcheck import check, expect


@check("The recall calculation is exact", concept="ml.feature_scaling")
def exact(s):
    got = s.call("review_ml_feature_scaling", [2, 4, 6])
    expect.close(got["mean"], 4.0, kind="closed_form", what="mean")
    expect.close(got["minimum"], 2.0, kind="closed_form", what="minimum")
    expect.close(got["maximum"], 6.0, kind="closed_form", what="maximum")
    expect.true(got["reviewed"] is True, "A completed review must set reviewed to True.")


@check("Empty input is rejected", category="edge", concept="ml.feature_scaling")
def empty(s):
    expect.raises(ValueError, s.fn("review_ml_feature_scaling"), [])


@check("Invalid input is rejected", category="edge", concept="ml.feature_scaling")
def invalid(s):
    expect.raises(ValueError, s.fn("review_ml_feature_scaling"), [1, float("nan")])
