from qcheck import check, expect


@check("share_price changed to 32.0 and the dilution recomputed")
def e1(s):
    expect.close(s.var("share_price"), 32.0, what="share_price")
    expect.close(s.var("diluted_shares"), 124.0 + 9 * (1 - 12 / 32) + 4 * (1 - 22 / 32) + 3 * (1 - 31 / 32),
                 rel=1e-9, what="diluted_shares")


@check("per_share_weighted divides the equity value by the weighted-average shares")
def e2(s):
    expected = s.var("equity_value") / s.var("weighted_average_shares")
    expect.close(s.var("per_share_weighted"), expected, rel=1e-9, what="per_share_weighted")


@check("leases_in_fcff set to True")
def e3(s):
    expect.true(s.var("leases_in_fcff") is True, "leases_in_fcff should be True")
    expect.close(s.var("equity_value"), 3355.0, tol=1e-6, what="equity_value")
