from qcheck import check, expect


@check("The recall calculation is exact", concept="ml.regularisation_path")
def exact(s):
    got = s.call("review_ml_regularisation_path", [2, 4, 6])
    expect.close(got["mean"], 4.0, kind="closed_form", what="mean")
    expect.close(got["minimum"], 2.0, kind="closed_form", what="minimum")
    expect.close(got["maximum"], 6.0, kind="closed_form", what="maximum")
    expect.true(got["reviewed"] is True, "A completed review must set reviewed to True.")


@check("Empty input is rejected", category="edge", concept="ml.regularisation_path")
def empty(s):
    expect.raises(ValueError, s.fn("review_ml_regularisation_path"), [])


@check("Invalid input is rejected", category="edge", concept="ml.regularisation_path")
def invalid(s):
    expect.raises(ValueError, s.fn("review_ml_regularisation_path"), [1, float("nan")])
