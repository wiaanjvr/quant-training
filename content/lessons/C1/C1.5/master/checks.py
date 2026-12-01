import copy

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect

SETTLE, END = "2026-10-30", "2027-10-29"
HOLDINGS = {"VHB019": 175_000, "VHB020": 300_000, "VHB021": 300_000, "VHB022": 225_000}
FRAME = pd.read_csv("bonds.csv")
ROWS = {r["bond_id"]: r for r in FRAME.to_dict("records")}


def pricer(row, settle):
    """Independent route: pandas month offsets for the schedule, numpy for the discounting."""
    f, c = int(row["coupons_per_year"]), float(row["coupon_rate"])
    step = pd.DateOffset(months=12 // f)
    maturity, when = pd.Timestamp(row["maturity_date"]), pd.Timestamp(settle)
    nxt = maturity
    while nxt - step > when:
        nxt = nxt - step
    n = len(pd.date_range(nxt, maturity, freq=pd.DateOffset(months=12 // f)))
    w = (nxt - when).days / (nxt - (nxt - step)).days
    flows = np.full(n, 100 * c / f)
    flows[-1] += 100
    return lambda y: float(flows @ (1 + y / f) ** -(w + np.arange(n))), 100 * c / f * (1 - w)


def ytm(bond_id, settle=SETTLE):
    dirty, accrued = pricer(ROWS[bond_id], settle)
    return brentq(lambda y: dirty(y) - accrued - float(ROWS[bond_id]["clean_price"]), 0.0, 1.0, xtol=1e-15)


YTM = {b: ytm(b) for b in ROWS}


def reference_table(frame):
    govs = frame[frame["kind"] == "government"]
    out = []
    for r in frame[frame["kind"] != "government"].to_dict("records"):
        same = govs[govs["currency"] == r["currency"]].copy()
        same["gap"] = (pd.to_datetime(same["maturity_date"]) - pd.Timestamp(r["maturity_date"])).abs()
        bench = same.sort_values(["gap", "maturity_date"]).iloc[0]["bond_id"]
        out.append({"bond_id": r["bond_id"], "benchmark": bench, "rating": r["rating"],
                    "spread_bps": (YTM[r["bond_id"]] - YTM[bench]) * 10_000})
    return out


TABLE = reference_table(FRAME)


def reference_fund(holdings, settle, end, shift):
    start = end_value = coupons = 0.0
    for bond_id, face in holdings.items():
        row = ROWS[bond_id]
        y = ytm(bond_id, settle)
        start += face / 100 * pricer(row, settle)[0](y)
        end_value += face / 100 * pricer(row, end)[0](y + shift)
        f = int(row["coupons_per_year"])
        paid = [d for d in pd.date_range(end=pd.Timestamp(row["maturity_date"]), periods=200, freq=pd.DateOffset(months=12 // f))
                if pd.Timestamp(settle) < d <= pd.Timestamp(end)]
        coupons += face * float(row["coupon_rate"]) / f * len(paid)
    return {"start_value": start, "end_value": end_value, "coupons": coupons,
            "price_return": end_value / start - 1, "total_return": (end_value + coupons) / start - 1}


def bonds(s):
    result = s.call("load_bonds", "bonds.csv")
    return result


def player_table(s):
    table = s.call("spread_table", bonds(s), SETTLE)
    expect.true(isinstance(table, list), "`spread_table(bonds, settle)` should return a list of dicts.")
    return table


def player_fund(s, holdings=HOLDINGS, settle=SETTLE, end=END, shift=0.015):
    result = s.call("fund_return", dict(holdings), bonds(s), settle, end, shift)
    expect.true(isinstance(result, dict), "`fund_return(...)` should return a dict.")
    return result


@check("One row per corporate bond, in file order", concept="fin.credit_ratings",
       feedback="Leave out the government bonds and keep the file's order; each row carries the keys the brief lists.")
def rows(s):
    table = player_table(s)
    expect.equal([r["bond_id"] for r in table], [r["bond_id"] for r in TABLE], what="the bond ids in spread_table(...)")
    expect.equal(sorted(table[0]), sorted(["bond_id", "issuer", "currency", "rating", "grade", "ytm", "benchmark", "spread_bps"]), what="the keys of each row")


@check("Each bond is measured against its own currency's nearest government bond", concept="fin.credit_ratings",
       feedback="The benchmark is a government bond in the same currency, the one whose maturity date is closest to the corporate bond's.")
def benchmarks(s):
    table = player_table(s)
    expect.equal([r["benchmark"] for r in table], [r["benchmark"] for r in TABLE], what="the benchmarks in spread_table(...)")


@check("Spreads in basis points", concept="fin.credit_ratings",
       feedback="The spread is the corporate bond's yield to maturity less its benchmark's, times 10,000.")
def spreads(s):
    table = player_table(s)
    for row, ref in zip(table, TABLE):
        expect.close(row["ytm"], YTM[ref["bond_id"]], kind="numerical", what=f"the ytm of {ref['bond_id']}")
        expect.close(row["spread_bps"], ref["spread_bps"], tol=1e-4, what=f"the spread of {ref['bond_id']} in bps")


@check("Ratings map to investment grade or high yield", concept="fin.credit_ratings",
       feedback="AAA, AA, A and BBB are investment grade; BB and B are high yield.")
def grades(s):
    table = player_table(s)
    for row in table:
        expected = "investment grade" if row["rating"] in ("AAA", "AA", "A", "BBB") else "high yield"
        expect.equal(row["grade"], expected, what=f"the grade of {row['bond_id']} ({row['rating']})")


@check("Median spread by rating", concept="fin.credit_ratings",
       feedback="Group the spreads by rating, sort each group, and take the middle value, or the mean of the two middle values for an even count.")
def medians(s):
    table = [dict(r) for r in TABLE]
    result = s.call("median_spreads", table)
    expected = {rating: float(np.median([r["spread_bps"] for r in TABLE if r["rating"] == rating])) for rating in {r["rating"] for r in TABLE}}
    expect.equal(sorted(result), sorted(expected), what="the ratings in median_spreads(...)")
    for rating, value in expected.items():
        expect.close(result[rating], value, tol=1e-9, what=f"median_spreads(...)['{rating}']")


@check("The gilt fund through a 1.5-point rise in yields", concept="fin.price_yield",
       feedback="Value each holding as face / 100 times its dirty price: at its own yield on the settlement date, and at that yield plus the shift on the end date.")
def fund_values(s):
    actual, expected = player_fund(s), reference_fund(HOLDINGS, SETTLE, END, 0.015)
    expect.close(actual["start_value"], expected["start_value"], kind="money", what="fund_return(...)['start_value']")
    expect.close(actual["end_value"], expected["end_value"], tol=0.01, what="fund_return(...)['end_value']")
    expect.close(actual["price_return"], expected["price_return"], tol=1e-8, what="fund_return(...)['price_return']")


@check("Coupons received make the total return", concept="fin.total_return",
       feedback="Count every coupon paid after the settlement date up to and including the end date, face x coupon rate / coupons per year each, and add them to the end value.")
def fund_total(s):
    actual, expected = player_fund(s), reference_fund(HOLDINGS, SETTLE, END, 0.015)
    expect.close(actual["coupons"], expected["coupons"], kind="money", what="fund_return(...)['coupons']")
    expect.close(actual["total_return"], expected["total_return"], tol=1e-8, what="fund_return(...)['total_return']")


@check("With no change in yields, the fund earns its carry", category="edge", concept="fin.time_value",
       feedback="With a shift of zero the bonds are revalued at their own yields a year on, and with the coupons the total return is positive.")
def no_shift(s):
    actual, expected = player_fund(s, shift=0.0), reference_fund(HOLDINGS, SETTLE, END, 0.0)
    expect.close(actual["total_return"], expected["total_return"], tol=1e-8, what="fund_return(..., shift=0.0)['total_return']")


@check("Hidden check", hidden=True, concept="fin.total_return",
       feedback="Another holding: euro bonds with annual coupons, government and corporate, over another period and a fall in yields. Each bond's own frequency decides its coupons and its discounting.")
def hidden_fund(s):
    holdings = {"VHB005": 200_000, "VHB010": 150_000, "VHB016": 1_000_000}
    actual, expected = player_fund(s, holdings, SETTLE, "2028-03-15", -0.0075), reference_fund(holdings, SETTLE, "2028-03-15", -0.0075)
    for key in ("start_value", "coupons"):
        expect.close(actual[key], expected[key], kind="money", what=f"{key} for another holding")
    for key in ("price_return", "total_return"):
        expect.close(actual[key], expected[key], tol=1e-8, what=f"{key} for another holding")


@check("Hidden check", hidden=True, category="edge", concept="fin.credit_ratings",
       feedback="A benchmark must be a government bond in the same currency even when another currency's government bond matures closer, and when two are equally near, the one maturing first is the benchmark.")
def hidden_benchmark(s):
    frame = FRAME.copy()
    extra = dict(ROWS["VHB045"], bond_id="VHB900", maturity_date="2035-07-01")
    frame = pd.concat([frame, pd.DataFrame([extra])], ignore_index=True)
    YTM["VHB900"] = YTM["VHB045"]
    ROWS["VHB900"] = extra
    try:
        own = s.call("load_bonds", "bonds.csv")
        added = dict(next(b for b in own if b["bond_id"] == "VHB045"), bond_id="VHB900", maturity_date="2035-07-01")
        table = s.call("spread_table", own + [added], SETTLE)
        expect.true(isinstance(table, list), "`spread_table` should return a list of dicts.")
        row = next(r for r in table if r["bond_id"] == "VHB900")
        expected = next(r for r in reference_table(frame) if r["bond_id"] == "VHB900")
        expect.equal(row["benchmark"], expected["benchmark"], what="the benchmark of a bond equally far from two government bonds")
    finally:
        YTM.pop("VHB900", None)
        ROWS.pop("VHB900", None)
