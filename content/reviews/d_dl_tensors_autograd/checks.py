from qcheck import check, expect


@check("The recall calculation is exact", concept="dl.tensors_autograd")
def exact(s):
    got = s.call("review_dl_tensors_autograd", [2, 4, 6])
    expect.close(got["mean"], 4.0, kind="closed_form", what="mean")
    expect.close(got["minimum"], 2.0, kind="closed_form", what="minimum")
    expect.close(got["maximum"], 6.0, kind="closed_form", what="maximum")
    expect.true(got["reviewed"] is True, "A completed review must set reviewed to True.")


@check("Empty input is rejected", category="edge", concept="dl.tensors_autograd")
def empty(s):
    expect.raises(ValueError, s.fn("review_dl_tensors_autograd"), [])


@check("Invalid input is rejected", category="edge", concept="dl.tensors_autograd")
def invalid(s):
    expect.raises(ValueError, s.fn("review_dl_tensors_autograd"), [1, float("nan")])
