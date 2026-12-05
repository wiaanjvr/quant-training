from qcheck import check, expect, short


def got(s, *args):
    out = s.call("fund_rate_risk", *args)
    expect.true(isinstance(out, dict) and {"dv01", "first_order", "second_order"} <= set(out),
                f"`fund_rate_risk{args}` should return a dict with dv01, first_order and second_order; it returned {short(out)}.")
    return out


@check("The foundation's DV01", concept="fi.modified_duration",
       feedback="One basis point is 0.0001 of a unit of yield: DV01 = modified x value x 0.0001, a positive number of euros.")
def dv01(s):
    expect.close(got(s, 2_400_000, 6.8, 61, 0.005)["dv01"], 6.8 * 2_400_000 * 1e-4, tol=1e-6, what="fund_rate_risk(...)['dv01']")


@check("A half-point rise and fall, to first and second order", concept="fi.duration_approximation",
       feedback="First order: -modified x shift x value. Second order adds 0.5 x convexity x shift squared x value, which is "
       "positive whichever way yields move.")
def moves(s):
    for shift in (0.005, -0.005):
        out = got(s, 2_400_000, 6.8, 61, shift)
        expect.close(out["first_order"], -6.8 * shift * 2_400_000, tol=1e-6, what=f"fund_rate_risk(..., {shift})['first_order']")
        expect.close(out["second_order"], (-6.8 * shift + 0.5 * 61 * shift**2) * 2_400_000, tol=1e-6,
                     what=f"fund_rate_risk(..., {shift})['second_order']")


@check("No move, no change", category="edge", concept="fi.duration_approximation",
       feedback="With shift = 0 both estimates are zero; the DV01 does not depend on the shift.")
def zero(s):
    out = got(s, 1_000_000, 4.0, 20, 0.0)
    expect.close(out["first_order"], 0.0, tol=1e-12, what="fund_rate_risk(1000000, 4.0, 20, 0.0)['first_order']")
    expect.close(out["second_order"], 0.0, tol=1e-12, what="fund_rate_risk(1000000, 4.0, 20, 0.0)['second_order']")
    expect.close(out["dv01"], 400.0, tol=1e-9, what="fund_rate_risk(1000000, 4.0, 20, 0.0)['dv01']")
