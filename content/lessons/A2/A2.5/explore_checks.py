from qcheck import check, expect


def _verdicts(screens, pe):
    """What each screen says about a company with the given P/E."""
    found = []
    for screen in screens:
        try:
            found.append(bool(screen({"ticker": "TEST", "pe": pe})))
        except Exception as exc:  # noqa: BLE001 - reported to the player in plain words
            expect.true(False, f"one of the screens raised {type(exc).__name__}: {exc}")
    return found


@check("each screen keeps its own limit")
def e1(s):
    screens = s.var("screens")
    expect.true(
        isinstance(screens, list) and len(screens) == 3 and all(callable(screen) for screen in screens),
        "`screens` should be a list of three rules, one for each limit",
    )
    expect.equal(_verdicts(screens, 12.0), [False, True, True], what="what the three screens say about a P/E of 12")
    expect.equal(_verdicts(screens, 18.0), [False, False, True], what="what the three screens say about a P/E of 18")


@check("two tallies keep separate totals")
def e2(s):
    expect.close(s.var("fees_total"), 2000.0, tol=1e-9, what="fees_total")
    expect.close(s.var("taxes_total"), 300.0, tol=1e-9, what="taxes_total")


@check("monthly returns compounded with reduce")
def e3(s):
    returns = s.var("monthly_returns")
    expect.true(isinstance(returns, list) and len(returns) >= 2, "`monthly_returns` should still be the list of returns")
    growth = 1.0
    for monthly in returns:
        growth *= 1 + monthly
    expect.close(s.var("compounded"), growth - 1, tol=1e-9, what="compounded")
    expect.true(s.uses_call("reduce"), "fold the returns with `reduce`")
