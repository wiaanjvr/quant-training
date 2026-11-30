import ast

from qcheck import check, expect


def _prices(s):
    prices = s.var("prices")
    expect.true(isinstance(prices, list) and len(prices) >= 2, "`prices` should still be a list of prices")
    return prices


@check("sixth price changed to 80 and the loop re-run")
def e1(s):
    prices = _prices(s)
    expect.true(len(prices) >= 6 and prices[5] == 80, "change the sixth price to 80")
    peak = prices[0]
    worst = 0.0
    for price in prices:
        if price > peak:
            peak = price
        if price / peak - 1 < worst:
            worst = price / peak - 1
    expect.close(s.var("worst"), worst, tol=1e-9, what="worst")


@check("months below the running peak counted")
def e2(s):
    prices = _prices(s)
    peak = prices[0]
    count = 0
    for price in prices:
        if price > peak:
            peak = price
        if price < peak:
            count += 1
    expect.equal(s.var("months_under_water"), count, what="months_under_water")


@check("first breach of -10% found with break")
def e3(s):
    prices = _prices(s)
    peak = prices[0]
    expected = None
    for month, price in enumerate(prices, start=1):
        if price > peak:
            peak = price
        if price / peak - 1 < -0.10:
            expected = month
            break
    expect.true(expected is not None, "with these prices the drawdown never passes -10%")
    expect.equal(s.var("first_breach"), expected, what="first_breach")
    expect.true(s.uses_node(ast.Break), "stop the second loop with `break`")
