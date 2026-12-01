import csv
import math

from qcheck import check, expect


def raw_curves():
    curves = {}
    with open("brent_futures.csv", newline="", encoding="utf-8") as handle:
        for r in csv.DictReader(handle):
            curves.setdefault(r["date"], {})[r["expiry"]] = float(r["price_usd"])
    return curves


def raw_spot():
    with open("commodities.csv", newline="", encoding="utf-8") as handle:
        return {r["date"]: float(r["price_usd"]) for r in csv.DictReader(handle) if r["commodity"] == "brent"}


def month_after(expiry):
    y, m = int(expiry[:4]), int(expiry[5:])
    return f"{y + m // 12:04d}-{m % 12 + 1:02d}"


def ref_navs(curves, nav_start):
    """By contract identity: on each roll date the fund buys the contract expiring the month after."""
    dates = sorted(curves)
    out, nav = [(dates[0], nav_start)], nav_start
    for a, b in zip(dates, dates[1:]):
        held = month_after(a[:7])
        nav *= curves[b][held] / curves[a][held]
        out.append((b, nav))
    return out


def ref_contango(curves):
    dates = sorted(curves)
    return [curves[d][month_after(d[:7])] / curves[d][d[:7]] - 1 for d in dates[:-1]]


def run(s, curves=None, spot=None, nav_start=None):
    curves = curves if curves is not None else s.call("load_curves", "brent_futures.csv")
    spot = spot if spot is not None else s.call("load_spot", "commodities.csv", "brent")
    if nav_start is None:
        return s.call("oil_report", curves, spot)
    return s.call("oil_report", curves, spot, nav_start=nav_start)


@check("The curves load by date and expiry", concept="py.dicts")
def loads(s):
    curves = s.call("load_curves", "brent_futures.csv")
    expect.equal(len(curves), 13, what="len(load_curves('brent_futures.csv'))")
    expect.equal(sorted(curves["2025-04-02"]), ["2025-04", "2025-05", "2025-06"], what="the expiries on 2025-04-02")
    expect.close(curves["2025-04-02"]["2025-05"], 47.06, kind="closed_form", what="curves['2025-04-02']['2025-05']")
    spot = s.call("load_spot", "commodities.csv", "brent")
    expect.close(spot["2026-04-02"], 55.71, kind="closed_form", what="load_spot(...)['2026-04-02']")
    expect.equal(len(spot), 783, what="len(load_spot('commodities.csv', 'brent'))")


@check("The fund's NAV path, holding the next expiry each month", concept="fin.commodities",
       feedback="After each roll the fund owns the contract expiring the following month. Its NAV moves by that contract's price on the next roll date over its price when bought. Comparing different contracts (or spot) on the two dates is the naive mistake.")
def navs(s):
    curves = raw_curves()
    got = s.call("roll_fund", s.call("load_curves", "brent_futures.csv"), 25.0)
    want = ref_navs(curves, 25.0)
    expect.equal([d for d, _ in got], [d for d, _ in want], what="the dates in roll_fund(...)")
    for (d, nav), (_, expected) in zip(got, want):
        expect.close(nav, expected, kind="closed_form", what=f"the NAV on {d}")


@check("Spot and fund returns over the year", concept="fin.simple_return",
       feedback="Both returns run from the first roll date to the last: spot from commodities.csv on those dates, the fund from its first and last NAVs.")
def returns(s):
    report, spot = run(s), raw_spot()
    expect.close(report["spot_return"], spot["2026-04-02"] / spot["2025-04-02"] - 1, kind="closed_form", what="report['spot_return']")
    expect.close(report["fund_return"], ref_navs(raw_curves(), 25.0)[-1][1] / 25.0 - 1, kind="closed_form", what="report['fund_return']")


@check("The contango at each of the twelve rolls", concept="fin.commodities",
       feedback="One figure per roll the fund made: on every roll date but the last, the next expiry's price over the expiring contract's, minus one.")
def contango(s):
    report = run(s)
    want = ref_contango(raw_curves())
    expect.equal(len(report["contango"]), 12, what="len(report['contango'])")
    expect.seq_close(list(report["contango"]), want, tol=1e-12, what="report['contango']")


@check("The roll cost reconciles fund and spot", concept="fin.commodities",
       feedback="The roll cost is (1 + fund) / (1 + spot) - 1. It must equal one over the product of (1 + contango) at every roll, minus one: if yours does not, the fund is holding the wrong contract somewhere.")
def roll_cost(s):
    report = run(s)
    product = math.prod(1 + c for c in ref_contango(raw_curves()))
    expect.close(report["roll_cost"], 1 / product - 1, kind="closed_form", what="report['roll_cost']")


@check("The letter line is exactly as specified", category="quality", concept="py.fstrings",
       feedback="Each figure with a sign and one decimal place, `:+.1%`.")
def line(s):
    expect.equal(run(s)["line"], "Brent +21.2%, fund -5.8%: rolling cost -22.3%", what="report['line']")


@check("The starting NAV is a parameter and does not change the returns", category="edge", concept="py.default_args")
def nav_start(s):
    report = run(s, nav_start=100.0)
    expect.close(report["fund_return"], ref_navs(raw_curves(), 25.0)[-1][1] / 25.0 - 1, kind="closed_form", what="report['fund_return'] with nav_start=100.0")


BACKWARDATION = {
    "2026-03-02": {"2026-04": 62.30, "2026-05": 61.40, "2026-03": 62.90},
    "2026-01-02": {"2026-01": 60.00, "2026-03": 58.30, "2026-02": 59.10},
    "2026-02-02": {"2026-04": 59.90, "2026-02": 61.80, "2026-03": 60.70},
}
SPOT = {"2026-01-02": 60.00, "2026-02-02": 61.80, "2026-03-02": 62.90}


@check("Hidden check", hidden=True, concept="fin.commodities",
       feedback="Another fund in backwardation, with dates and expiries in no particular order: later contracts are cheaper, so rolling earns rather than costs. The fund still holds the next expiry after each roll, found by its month, not by its price or its position in the file.")
def hidden_backwardation(s):
    curves = {d: dict(c) for d, c in BACKWARDATION.items()}
    report = run(s, curves, dict(SPOT))
    want = ref_navs(BACKWARDATION, 25.0)
    expect.close(report["fund_return"], want[-1][1] / 25.0 - 1, kind="closed_form", what="the hidden fund's return")
    expect.seq_close(list(report["contango"]), ref_contango(BACKWARDATION), tol=1e-12, what="the hidden fund's contango")
    expect.true(report["roll_cost"] > 0, "In backwardation rolling should add to the return: the roll cost should be positive.")
