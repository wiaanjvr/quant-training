import ast

from qcheck import check, expect


def _holdings(s):
    holdings = s.var("holdings")
    expect.true(
        isinstance(holdings, list) and len(holdings) >= 2 and all(isinstance(h, dict) for h in holdings),
        "`holdings` should still be the list of holding dicts",
    )
    return holdings


@check("ranked by one-year return with a lambda key")
def e1(s):
    holdings = _holdings(s)
    expected = [h["ticker"] for h in sorted(holdings, key=lambda h: h["return_1y"], reverse=True)]
    by_return = s.var("by_return")
    expect.true(isinstance(by_return, list), "`by_return` should be a list")
    actual = [item["ticker"] if isinstance(item, dict) else item for item in by_return]
    expect.equal(actual, expected, what="the tickers in by_return")
    expect.true(s.uses_node(ast.Lambda), "use a `lambda` as the sort key")


@check("the shared default list was observed")
def e2(s):
    second = s.var("second")
    expect.true(
        isinstance(second, list) and "HLX" in second and "ORB" in second,
        "`second` should be what a second call to add_ticker returned",
    )


@check("expensive built from the holdings with a meaningful P/E above 15")
def e3(s):
    holdings = _holdings(s)
    expected = [h["ticker"] for h in holdings if h["pe"] is not None and h["pe"] > 15]
    expect.equal(s.var("expensive"), expected, what="expensive")
