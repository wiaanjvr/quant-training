from qcheck import CheckFailed, check, expect

TAMBOTI = (64.0, 0.05, 300.0, 0.15397, 0.11130, 0.27)
KEYS = ["enterprise_value", "equity_value", "wacc"]


def bisect_value(F, g, D, re, rd, t):
    """Independent route: bisection on the enterprise value, between the debt and a very large value."""
    def gap(v):
        rate = ((v - D) * re + D * rd * (1 - t)) / v
        return F / (rate - g) - v if rate > g else float("inf")
    lo, hi = D * (1 + 1e-12) + 1e-9, 1e7
    if gap(lo) <= 0:
        return None
    for _ in range(300):
        mid = (lo + hi) / 2
        if gap(mid) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def book_reference(F, g, D, BE, re, rd, t):
    rate = (BE * re + D * rd * (1 - t)) / (BE + D)
    return {"wacc": rate, "enterprise_value": F / (rate - g), "equity_value": F / (rate - g) - D}


def result(s, name, *args, what):
    out = s.call(name, *args)
    if not isinstance(out, dict):
        raise CheckFailed(f"`{what}` should return a dict, but it returned {type(out).__name__}.")
    if sorted(out) != KEYS:
        raise CheckFailed(f"`{what}` should have exactly the keys 'wacc', 'enterprise_value' and 'equity_value'; it has {sorted(out)}.")
    return out


@check(
    "consistent_valuation: Tamboti Cold Storage",
    concept="val.wacc_pitfalls",
    feedback="The answer must satisfy two conditions at once: it is the growing perpetuity at the WACC, and the WACC "
    "is weighted with its own equity value (enterprise value minus debt) and the debt.",
)
def tamboti(s):
    out = result(s, "consistent_valuation", *TAMBOTI, what="consistent_valuation(64.0, 0.05, 300.0, 0.15397, 0.1113, 0.27)")
    expect.close(out["enterprise_value"], bisect_value(*TAMBOTI), tol=1e-6, rel=1e-9,
                 what='consistent_valuation(...)["enterprise_value"] for Tamboti')


@check(
    "The consistent value is a fixed point",
    category="numerical",
    concept="val.capital_structure_weights",
    feedback="Recompute the WACC from your own enterprise and equity values and the debt, and value the perpetuity "
    "at it: you should get your enterprise value back. If not, the iteration stopped early or the weights use a "
    "value other than the one returned.",
)
def fixed_point(s):
    F, g, D, re, rd, t = TAMBOTI
    out = result(s, "consistent_valuation", *TAMBOTI, what="consistent_valuation(...) for Tamboti")
    v, e = out["enterprise_value"], out["equity_value"]
    expect.close(e, v - D, tol=1e-6, what='equity_value against enterprise_value minus debt')
    rate = (e * re + D * rd * (1 - t)) / (e + D)
    expect.close(out["wacc"], rate, rel=1e-9, what='the reported wacc against the WACC at its own weights')
    expect.close(F / (rate - g), v, tol=1e-6, rel=1e-9, what="the perpetuity at that WACC against enterprise_value")


@check(
    "book_weight_valuation: the shortcut for Tamboti",
    concept="val.capital_structure_weights",
    feedback="The shortcut weights the WACC with book equity and debt, then values the same perpetuity at it. Equity "
    "value is the enterprise value less the debt.",
)
def book(s):
    args = (64.0, 0.05, 300.0, 250.0, 0.15397, 0.11130, 0.27)
    out = result(s, "book_weight_valuation", *args, what="book_weight_valuation(64.0, 0.05, 300.0, 250.0, ...)")
    ref = book_reference(*args)
    for key in KEYS:
        expect.close(out[key], ref[key], rel=1e-9, what=f'book_weight_valuation(...)["{key}"]')


@check("With no debt, the WACC is the cost of equity", category="edge", concept="val.wacc")
def unlevered(s):
    out = result(s, "consistent_valuation", 50.0, 0.04, 0.0, 0.12, 0.09, 0.27, what="consistent_valuation(50.0, 0.04, 0.0, ...)")
    expect.close(out["wacc"], 0.12, rel=1e-9, what='consistent_valuation(50.0, 0.04, 0.0, 0.12, 0.09, 0.27)["wacc"]')
    expect.close(out["enterprise_value"], 50.0 / 0.08, rel=1e-9, what='consistent_valuation(50.0, 0.04, 0.0, ...)["enterprise_value"]')


@check(
    "Impossible cases raise ValueError",
    category="edge",
    concept="val.wacc_pitfalls",
    feedback="If the cost of equity is not above growth, no perpetuity has a finite value. If the cash flow is too "
    "small to cover the debt's after-tax interest net of growth, every candidate value leaves the equity worthless: "
    "there is nothing consistent to report.",
)
def impossible(s):
    fn = s.fn("consistent_valuation")
    expect.raises(ValueError, fn, 64.0, 0.16, 300.0, 0.15397, 0.11130, 0.27, what="consistent_valuation with growth above the cost of equity")
    expect.raises(ValueError, fn, 5.0, 0.05, 300.0, 0.15397, 0.11130, 0.27, what="consistent_valuation(5.0, 0.05, 300.0, ...)")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="val.wacc_pitfalls",
    feedback="A hidden case is heavily indebted: debt is many times the annual cash flow. Repeating value, weights, "
    "value then overshoots further at every step and never settles. Solve the two conditions together, with a "
    "root-finder on the value or with algebra.",
)
def heavily_indebted(s):
    for args in [(30.0, 0.05, 500.0, 0.15397, 0.11130, 0.27), (12.0, 0.03, 260.0, 0.11, 0.075, 0.25)]:
        out = result(s, "consistent_valuation", *args, what="consistent_valuation on a hidden case")
        expect.close(out["enterprise_value"], bisect_value(*args), tol=1e-6, rel=1e-9,
                     what='consistent_valuation(...)["enterprise_value"] on a hidden case')


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="val.wacc",
    feedback="A hidden case gives the shortcut so much cheap debt that its WACC falls to the growth rate. The "
    "perpetuity then has no finite value, and the function must raise ValueError rather than divide.",
)
def shortcut_breaks(s):
    expect.raises(ValueError, s.fn("book_weight_valuation"), 40.0, 0.07, 900.0, 50.0, 0.15, 0.08, 0.27,
                  what="book_weight_valuation on a hidden case")
