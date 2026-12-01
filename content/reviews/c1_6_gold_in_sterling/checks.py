from qcheck import check, expect


def in_pounds(nav0, nav1, usd_gbp0, usd_gbp1):
    """Value one unit in pounds on each date and compare."""
    return (nav1 / usd_gbp1) / (nav0 / usd_gbp0) - 1


@check("KGLD's year in pounds", concept="fin.fx_return",
       feedback="A sterling client's currency return is the change in pounds per dollar, which is the inverse of the rate given. The returns then multiply.")
def gold(s):
    result = s.call("sterling_return", 37.7227 / 33.2727 - 1, 1.261772, 1.300531)
    expect.true(isinstance(result, tuple) and len(result) == 2, f"`sterling_return(...)` should return (total, currency); it returned {result!r}.")
    total, currency = result
    expect.close(currency, (1 / 1.300531) / (1 / 1.261772) - 1, kind="closed_form", what="the currency return")
    expect.close(total, in_pounds(33.2727, 37.7227, 1.261772, 1.300531), kind="closed_form", what="the return in pounds")


@check("An unchanged pound", category="edge", concept="fin.fx_return")
def flat(s):
    total, currency = s.call("sterling_return", 0.05, 1.25, 1.25)
    expect.close(currency, 0.0, kind="closed_form", what="the currency return")
    expect.close(total, 0.05, kind="closed_form", what="the return in pounds")


@check("A falling pound helps a dollar holding", concept="fin.fx_return",
       feedback="When the pound falls, each dollar buys more pounds: the currency return is positive.")
def weak_pound(s):
    total, currency = s.call("sterling_return", -0.02, 1.30, 1.20)
    expect.close(currency, 1.30 / 1.20 - 1, kind="closed_form", what="the currency return")
    expect.close(total, in_pounds(100.0, 98.0, 1.30, 1.20), kind="closed_form", what="the return in pounds")
