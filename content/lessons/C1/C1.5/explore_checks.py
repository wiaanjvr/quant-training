from qcheck import check, expect


def price(coupon_rate, years, ytm, f=2):
    n = round(years * f)
    return sum(100 * coupon_rate / f / (1 + ytm / f) ** k for k in range(1, n + 1)) + 100 / (1 + ytm / f) ** n


@check("long and short bonds after a one-point rise")
def e1(s):
    expect.close(s.var("long_change"), price(0.04, 30, 0.05) / price(0.04, 30, 0.04) - 1, tol=1e-9, what="long_change")
    expect.close(s.var("short_change"), price(0.04, 2, 0.05) / price(0.04, 2, 0.04) - 1, tol=1e-9, what="short_change")


@check("a tighter tolerance")
def e2(s):
    expect.close(s.var("tolerance"), 1e-10, tol=1e-15, what="tolerance")
    expect.equal(s.var("steps"), 34, what="steps")


@check("a price outside the bracket")
def e3(s):
    expect.close(s.var("target"), 250.0, tol=1e-9, what="target")
    expect.true(s.var("found") < 1e-5, "With a target of 250 the search should run to the bottom of its bracket.")


@check("a premium bond")
def e4(s):
    expect.close(s.var("premium_price"), price(0.06, 10, 0.04), tol=1e-9, what="premium_price")
