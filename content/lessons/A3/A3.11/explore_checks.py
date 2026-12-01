from qcheck import check, expect


def _number(s, name):
    value = s.var(name)
    try:
        return float(value)
    except (TypeError, ValueError):
        expect.true(False, f"`{name}` should be a number")


@check("brentq was given a bracket with no sign change")
def e1(s):
    error = s.error or {}
    expect.true(
        error.get("type") == "ValueError" and "sign" in (error.get("message") or ""),
        "change `low` to 0.5 so that the NPV has the same sign at both ends of the bracket",
    )


@check("both roots of a two-sign-change cash flow were found")
def e2(s):
    low = _number(s, "root_low")
    high = _number(s, "root_high")
    expect.true(
        abs(low - 0.10) < 1e-6 and abs(high - 0.20) < 1e-6,
        "`root_low` and `root_high` should be the two rates, 0.10 and 0.20, that make the NPV zero",
    )


@check("excess kurtosis of daily returns was measured")
def e3(s):
    expect.true(s.uses_call("kurtosis"), "use `stats.kurtosis(returns)`")
    value = _number(s, "excess_kurtosis")
    expect.true(value > 0.5, "`excess_kurtosis` should be `stats.kurtosis(returns)` for a share's daily returns")


@check("the deposit curve was extrapolated")
def e4(s):
    value = _number(s, "rate_120m")
    expect.close(value, 0.025, tol=1e-9, what="rate_120m")
