import csv

import numpy as np

from qcheck import check, expect

QUOTES = {"MWEI": (59.3520, 59.3758)}
FUNDS = ["MWEI", "MWEF", "HAEF"]
START, END = "2023-11-01", "2026-10-30"


def history(fund_id, start, end):
    with open("fund_prices.csv", newline="", encoding="utf-8") as handle:
        rows = sorted((r for r in csv.DictReader(handle) if r["fund_id"] == fund_id and start <= r["date"] <= end), key=lambda r: r["date"])
    with open("index.csv", newline="", encoding="utf-8") as handle:
        index = {r["date"]: float(r["level"]) for r in csv.DictReader(handle)}
    nav = np.array([float(r["nav"]) for r in rows])
    level = np.array([index[r["date"]] for r in rows])
    return nav, level


def reference(amount, gross, fund_ids, quotes, start, end, years):
    """Drag through log growth rates; final value as units bought, grown and sold."""
    out = {}
    for fund_id in fund_ids:
        nav, level = history(fund_id, start, end)
        n = len(nav) - 1
        log_excess = np.log(nav[-1] / nav[0]) - np.log(level[-1] / level[0])
        drag = 1 - np.exp(log_excess * 252 / n)
        if fund_id in quotes:
            bid, ask = quotes[fund_id]
            units = amount / ask
            entry, exit_cost = ask / nav[-1] - 1, (ask - bid) / 2 / ((ask + bid) / 2)
        else:
            units, entry, exit_cost = amount / nav[-1], 0.0, 0.0
        nav_later = nav[-1] * ((1 + gross) * (1 - drag)) ** years
        final = units * nav_later * (1 - exit_cost)
        out[fund_id] = {"drag": float(drag), "entry": float(entry), "exit": float(exit_cost), "final": float(final),
                        "cost": amount * (1 + gross) ** years - float(final)}
    return out


def run(s, amount=1_000_000, gross=0.06, fund_ids=FUNDS, quotes=QUOTES, start=START, end=END, years=None):
    prices = s.call("load_prices", "fund_prices.csv")
    index = s.call("load_index", "index.csv")
    if years is None:
        return s.call("memo", amount, gross, list(fund_ids), prices, index, dict(quotes), start, end)
    return s.call("memo", amount, gross, list(fund_ids), prices, index, dict(quotes), start, end, years=years)


@check("Realised drags over three years", concept="fin.tracking_difference",
       feedback="Compare the fund's NAV growth with the index's over the same days, then annualise the ratio with the power 252 / n, where n is the number of daily returns (days in the window minus one).")
def drags(s):
    got, want = run(s), reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 30)
    for fund_id in FUNDS:
        expect.close(got[fund_id]["drag"], want[fund_id]["drag"], kind="closed_form", what=f"memo(...)['{fund_id}']['drag']")


@check("Dealing costs: the ask on entry and half the spread on exit for the ETF", concept="fin.etf_mechanics",
       feedback="Entry is the ask over the NAV on the last day, minus one (today it is slightly negative: MWEI trades a touch below NAV). Exit is half the spread over the mid, (ask - bid) / (ask + bid).")
def mwei_dealing(s):
    got, want = run(s)["MWEI"], reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 30)["MWEI"]
    expect.close(got["entry"], want["entry"], kind="closed_form", what="memo(...)['MWEI']['entry']")
    expect.close(got["exit"], want["exit"], kind="closed_form", what="memo(...)['MWEI']['exit']")


@check("Open-ended funds deal at NAV: no entry or exit cost", category="edge", concept="fin.pooled_vehicles",
       feedback="A fund with no quote deals directly with the fund at NAV: no spread and no premium, so both costs are zero.")
def open_ended(s):
    got = run(s)
    for fund_id in ("MWEF", "HAEF"):
        expect.close(got[fund_id]["entry"], 0.0, tol=1e-15, what=f"memo(...)['{fund_id}']['entry']")
        expect.close(got[fund_id]["exit"], 0.0, tol=1e-15, what=f"memo(...)['{fund_id}']['exit']")


@check("Thirty-year final values", concept="fin.fees",
       feedback="Divide the amount by (1 + entry), compound ((1 + gross) x (1 - drag)) for the years, then take off the exit cost. The drag compounds; the dealing costs happen once each.")
def finals(s):
    got, want = run(s), reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 30)
    for fund_id in FUNDS:
        expect.close(got[fund_id]["final"], want[fund_id]["final"], kind="money", what=f"memo(...)['{fund_id}']['final']")


@check("Cost against the index held for nothing", concept="fin.fees",
       feedback="The benchmark is the amount compounded at the gross return alone, with no drag and no dealing: subtract each fund's final value from it.")
def costs(s):
    got, want = run(s), reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 30)
    for fund_id in FUNDS:
        expect.close(got[fund_id]["cost"], want[fund_id]["cost"], kind="money", what=f"memo(...)['{fund_id}']['cost']")


@check("The ranking runs from best final value to worst", concept="fin.fees")
def ranking(s):
    got, want = run(s), reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 30)
    expected = sorted(FUNDS, key=lambda f: want[f]["final"], reverse=True)
    expect.equal(got["ranking"], expected, what="memo(...)['ranking']")


@check("The horizon is a default argument", category="edge", concept="py.default_args")
def horizon(s):
    got = run(s, years=10)
    want = reference(1_000_000, 0.06, FUNDS, QUOTES, START, END, 10)
    expect.close(got["MWEF"]["final"], want["MWEF"]["final"], kind="money", what="memo(..., years=10)['MWEF']['final']")


@check("The inputs are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    prices = s.call("load_prices", "fund_prices.csv")
    index = s.call("load_index", "index.csv")
    s.expect_no_mutation("memo", 1_000_000, 0.06, list(FUNDS), prices, index, dict(QUOTES), START, END)


@check("Hidden check", hidden=True, concept="fin.tracking_difference",
       feedback="A one-year window, a different amount, return and horizon, and the funds in another order. The drag must use only the window's days, and n must come from the window, not from the whole history.")
def hidden_year(s):
    funds = ["HAEF", "MWEF", "MWEI"]
    got = run(s, 250_000, 0.045, funds, QUOTES, "2025-10-30", "2026-10-30", years=20)
    want = reference(250_000, 0.045, funds, QUOTES, "2025-10-30", "2026-10-30", 20)
    for fund_id in funds:
        expect.close(got[fund_id]["drag"], want[fund_id]["drag"], kind="closed_form", what=f"the hidden memo's drag for {fund_id}")
        expect.close(got[fund_id]["final"], want[fund_id]["final"], kind="money", what=f"the hidden memo's final value for {fund_id}")
    expect.equal(got["ranking"], sorted(funds, key=lambda f: want[f]["final"], reverse=True), what="the hidden memo's ranking")


@check("Hidden check", hidden=True, category="edge", concept="fin.etf_mechanics",
       feedback="Both index funds quoted on the exchange this time, with a wider spread on one of them. Every listed fund pays its own ask on entry and its own half-spread on exit.")
def hidden_quotes(s):
    quotes = {"MWEI": (59.30, 59.44), "MWEF": (21.06, 21.11)}
    got = run(s, quotes=quotes)
    want = reference(1_000_000, 0.06, FUNDS, quotes, START, END, 30)
    for fund_id in ("MWEI", "MWEF"):
        expect.close(got[fund_id]["entry"], want[fund_id]["entry"], kind="closed_form", what=f"the hidden entry cost for {fund_id}")
        expect.close(got[fund_id]["final"], want[fund_id]["final"], kind="money", what=f"the hidden final value for {fund_id}")
