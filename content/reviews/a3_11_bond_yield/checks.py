from qcheck import check, expect


def reference(price, coupon_rate, years):
    """Bisection, independently of brentq."""
    def error(y):
        value = sum(coupon_rate * 100 / (1 + y) ** k for k in range(1, years + 1)) + 100 / (1 + y) ** years
        return value - price

    lo, hi = -0.99, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if (error(mid) > 0) == (error(lo) > 0):
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


@check(
    "A bond priced at par yields its coupon",
    concept="ds.scipy_optimize",
    feedback="At a yield equal to the coupon rate, every coupon and the principal discount back to exactly "
    "100. If this fails, check that the 100 is paid with the last coupon and discounted by the last year.",
)
def par(s):
    s.expect_call("yield_to_maturity", 100.0, 0.045, 6, returns=0.045, tol=1e-9)


@check(
    "Naledi's bond: 4.5% coupons, six years, priced at 96.80",
    concept="ds.scipy_optimize",
    feedback="A price below 100 means the yield is above the coupon rate. The function whose zero you want "
    "is the discounted payments minus the price.",
)
def naledi(s):
    s.expect_call("yield_to_maturity", 96.80, 0.045, 6, returns=reference(96.80, 0.045, 6), tol=1e-9)


@check("A premium bond yields less than its coupon", concept="ds.scipy_optimize")
def premium(s):
    s.expect_call("yield_to_maturity", 104.25, 0.06, 4, returns=reference(104.25, 0.06, 4), tol=1e-9)


@check("A zero-coupon bond has a closed-form yield", category="edge", concept="ds.scipy_optimize")
def zero_coupon(s):
    s.expect_call("yield_to_maturity", 80.0, 0.0, 5, returns=1.25 ** (1 / 5) - 1, tol=1e-9)


@check(
    "An impossible price raises ValueError",
    category="edge",
    concept="ds.scipy_optimize",
    feedback="Evaluate the price error at -0.99 and at 1.0 before calling brentq. A price of zero or below "
    "cannot be produced by any yield in the range, so there is no sign change to search.",
)
def impossible(s):
    expect.raises(ValueError, s.fn("yield_to_maturity"), 0.0, 0.04, 5, what="yield_to_maturity(0.0, 0.04, 5)")
