from qcheck import check, expect

NAVS = [("2025-12-31", 1.000), ("2026-03-31", 0.995), ("2026-06-30", 1.004), ("2026-09-30", 0.991), ("2026-12-31", 1.000)]
DIST = {"2026-03-31": 0.011, "2026-06-30": 0.011, "2026-09-30": 0.011, "2026-12-31": 0.011}


def reference(navs, distributions):
    growth = 1.0
    for i in range(1, len(navs)):
        growth *= (navs[i][1] + distributions.get(navs[i][0], 0.0)) / navs[i - 1][1]
    return growth - 1


@check("Distributions are reinvested", concept="fin.total_return",
       feedback="Multiply each period's (NAV plus distribution) over the previous NAV. Adding the distributions to the final NAV ignores reinvestment.")
def reinvested(s):
    s.expect_call("fund_total_return", list(NAVS), dict(DIST), returns=reference(NAVS, DIST), tol=1e-12)


@check("No distributions gives the NAV return", category="edge", concept="fin.total_return")
def none(s):
    s.expect_call("fund_total_return", list(NAVS), {}, returns=0.0, tol=1e-12)


@check("A distribution on the first date is ignored", category="edge", concept="fin.total_return")
def first(s):
    s.expect_call("fund_total_return", list(NAVS), dict(DIST, **{"2025-12-31": 0.05}), returns=reference(NAVS, DIST), tol=1e-12)
