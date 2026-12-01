import csv

import numpy as np

from qcheck import check, expect

START, END = "2025-10-30", "2026-10-30"
ORDER = ["MWEI", "MWEF", "HAEF", "SGBE", "KGLD", "CPIT"]
TRACKERS = {"MWEI", "MWEF", "HAEF"}


def raw():
    with open("fund_prices.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    with open("index.csv", newline="", encoding="utf-8") as handle:
        index = {r["date"]: float(r["level"]) for r in csv.DictReader(handle)}
    return rows, index


def reference(fund_id, start, end):
    """Straight from the rows, with numpy for the statistics."""
    rows, index = raw()
    mine = sorted((r for r in rows if r["fund_id"] == fund_id and start <= r["date"] <= end), key=lambda r: r["date"])
    nav = np.array([float(r["nav"]) for r in mine])
    out = {"nav_return": nav[-1] / nav[0] - 1}
    if mine[0]["market_price"]:
        px = np.array([float(r["market_price"]) for r in mine])
        prem = px / nav - 1
        out.update(price_return=px[-1] / px[0] - 1, premium=prem[-1], premium_low=prem.min(), premium_high=prem.max())
    if fund_id in TRACKERS:
        lv = np.array([index[r["date"]] for r in mine])
        daily = nav[1:] / nav[:-1] - lv[1:] / lv[:-1]
        out.update(tracking_difference=out["nav_return"] - (lv[-1] / lv[0] - 1),
                   tracking_error=float(np.std(daily, ddof=1) * np.sqrt(252)))
    return {key: float(value) for key, value in out.items()}


def sheet(s, start=START, end=END):
    funds = s.call("load_funds", "funds.csv")
    prices = s.call("load_prices", "fund_prices.csv")
    index = s.call("load_index", "index.csv")
    result = s.call("review", funds, prices, index, start, end)
    expect.true(isinstance(result, list) and len(result) == 6, "`review(...)` should return a list with one dict per fund (six).")
    return {row["fund_id"]: row for row in result}


@check("The fund list loads in file order, charges as floats", concept="fin.pooled_vehicles")
def loads_funds(s):
    funds = s.call("load_funds", "funds.csv")
    expect.equal(list(funds), ORDER, what="list(load_funds('funds.csv'))")
    expect.is_type(funds["MWEI"]["ongoing_charge"], float, what="funds['MWEI']['ongoing_charge']")
    expect.close(funds["HAEF"]["ongoing_charge"], 0.014, kind="closed_form", what="funds['HAEF']['ongoing_charge']")


@check("Prices load as (nav, market_price) tuples, None where there is no market price", category="edge", concept="fin.pooled_vehicles",
       feedback="An open-ended fund's market_price is an empty string in the file. float('') raises, and 0.0 would be a lie: store None.")
def loads_prices(s):
    prices = s.call("load_prices", "fund_prices.csv")
    expect.equal(len(prices["CPIT"]), 783, what="len(prices['CPIT'])")
    expect.equal(prices["CPIT"]["2026-10-30"], (1.3793, 1.271), what="prices['CPIT']['2026-10-30']")
    expect.equal(prices["MWEF"]["2026-10-30"], (21.0826, None), what="prices['MWEF']['2026-10-30']")
    index = s.call("load_index", "index.csv")
    expect.close(index["2026-10-30"], 1139.57, kind="closed_form", what="load_index(...)['2026-10-30']")


@check("Every fund once, in the file's order", concept="py.dicts")
def order(s):
    funds = s.call("load_funds", "funds.csv")
    prices = s.call("load_prices", "fund_prices.csv")
    index = s.call("load_index", "index.csv")
    result = s.call("review", funds, prices, index, START, END)
    expect.equal([row["fund_id"] for row in result], ORDER, what="the fund_ids in review(...)")


@check("MWEI: NAV and price returns, premium and its range", concept="fin.etf_mechanics",
       feedback="Premiums are market price over NAV minus one on each day of the window; the range is the lowest and highest of them, the premium the last.")
def mwei(s):
    got, want = sheet(s)["MWEI"], reference("MWEI", START, END)
    for key in ("nav_return", "price_return", "premium", "premium_low", "premium_high"):
        expect.close(got[key], want[key], kind="closed_form", what=f"MWEI's {key}")


@check("Open-ended funds have no price return or premium", category="edge", concept="fin.pooled_vehicles",
       feedback="MWEF and HAEF deal at NAV; every market-price measure is None for them, while their NAV return still counts.")
def open_ended(s):
    rows = sheet(s)
    for fund_id in ("MWEF", "HAEF"):
        for key in ("price_return", "premium", "premium_low", "premium_high"):
            expect.true(rows[fund_id][key] is None, f"{fund_id}'s {key} should be None; it is {rows[fund_id][key]!r}.")
        expect.close(rows[fund_id]["nav_return"], reference(fund_id, START, END)["nav_return"], kind="closed_form", what=f"{fund_id}'s nav_return")


@check("CPIT spent the year at a discount", concept="fin.etf_mechanics",
       feedback="An investment trust's price is set by buyers and sellers alone. Its premium is negative throughout: report the numbers, signs included.")
def cpit(s):
    got, want = sheet(s)["CPIT"], reference("CPIT", START, END)
    for key in ("price_return", "premium", "premium_low", "premium_high"):
        expect.close(got[key], want[key], kind="closed_form", what=f"CPIT's {key}")


@check("Tracking differences of the three index funds", concept="fin.tracking_difference",
       feedback="The fund's NAV return minus the index's return over exactly the same days. Use the NAV, not the market price: the fund's management is measured by its NAV.")
def differences(s):
    rows = sheet(s)
    for fund_id in ("MWEI", "MWEF", "HAEF"):
        expect.close(rows[fund_id]["tracking_difference"], reference(fund_id, START, END)["tracking_difference"], kind="closed_form", what=f"{fund_id}'s tracking_difference")


@check("Tracking errors: sample standard deviation, times the square root of 252", concept="fin.tracking_difference",
       feedback="Daily NAV return minus daily index return, then statistics.stdev (n - 1) times math.sqrt(252). pstdev divides by n and comes out slightly low.")
def errors(s):
    rows = sheet(s)
    for fund_id in ("MWEI", "MWEF", "HAEF"):
        expect.close(rows[fund_id]["tracking_error"], reference(fund_id, START, END)["tracking_error"], kind="closed_form", what=f"{fund_id}'s tracking_error")


@check("Funds not benchmarked to the index get no tracking figures", category="edge", concept="fin.indices",
       feedback="A bond ETF, a gold ETC and a property trust are not trying to follow the equity index. Measuring them against it would be meaningless: None.")
def not_trackers(s):
    rows = sheet(s)
    for fund_id in ("SGBE", "KGLD", "CPIT"):
        expect.true(rows[fund_id]["tracking_difference"] is None and rows[fund_id]["tracking_error"] is None,
                    f"{fund_id}'s tracking figures should be None.")


@check("Hidden check", hidden=True, concept="fin.tracking_difference",
       feedback="Another window, three years long. Every measure must come from the window's own first and last days and from every day in between, for every fund.")
def hidden_window(s):
    rows = sheet(s, "2023-11-01", "2026-10-30")
    for fund_id in ORDER:
        want = reference(fund_id, "2023-11-01", "2026-10-30")
        for key, value in want.items():
            expect.close(rows[fund_id][key], value, kind="closed_form", what=f"{fund_id}'s {key} over the hidden window")
