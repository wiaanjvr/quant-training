import csv
from datetime import date

import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

with open("bonds.csv", encoding="utf-8", newline="") as handle:
    BONDS = list(csv.DictReader(handle))
IDS = [row["bond_id"] for row in BONDS]


def months_back(day, months):
    total = day.year * 12 + day.month - 1 - months
    return date(total // 12, total % 12 + 1, day.day)


def reference_schedule(row):
    """Remaining payments with the standard library only, independent of bond_tools.py."""
    m = int(row["coupons_per_year"])
    step = 12 // m
    maturity, settle = date.fromisoformat(row["maturity_date"]), date.fromisoformat(row["price_date"])
    following = maturity
    while months_back(following, step) > settle:
        following = months_back(following, step)
    previous = months_back(following, step)
    w = (following - settle).days / (following - previous).days
    count = 1 + (maturity.year * 12 + maturity.month - following.year * 12 - following.month) // step
    coupon = 100 * float(row["coupon_rate"]) / m
    flows = [coupon] * count
    flows[-1] += 100
    return [(w + k) / m for k in range(count)], flows, coupon * (1 - w), m


def p0(y, t, f, m):
    return sum(c * (1 + y / m) ** (-m * s) for s, c in zip(t, f))


def p1(y, t, f, m):
    """Complex-step derivative of the price: exact, and independent of the chain-rule formula."""
    return p0(complex(y, 1e-30), t, f, m).imag / 1e-30


def p2(y, t, f, m):
    slope = lambda z: sum(-s * c * (1 + z / m) ** (-m * s - 1) for s, c in zip(t, f))
    return slope(complex(y, 1e-30)).imag / 1e-30


REF = {}
for _row in BONDS:
    _t, _f, _acc, _m = reference_schedule(_row)
    _y = brentq(lambda y: p0(y, _t, _f, _m) - (float(_row["clean_price"]) + _acc), -0.999 * _m, 1e4, xtol=1e-15)
    _p = p0(_y, _t, _f, _m)
    REF[_row["bond_id"]] = dict(t=_t, f=_f, m=_m, y=_y, price=_p, D=-p1(_y, _t, _f, _m) / _p, C=p2(_y, _t, _f, _m) / _p)


def reference_shock(shock):
    rows = {}
    for bond_id, r in REF.items():
        first = -r["D"] * shock
        rows[bond_id] = dict(first_order=first, second_order=first + 0.5 * r["C"] * shock**2,
                             repriced=p0(r["y"] + shock, r["t"], r["f"], r["m"]) / r["price"] - 1)
    return pd.DataFrame.from_dict(rows, orient="index")


def table(s, name, *args, columns, label):
    got = s.call(name, pd.read_csv("bonds.csv"), *args)
    what = f"{name}(bonds{label})"
    expect.true(isinstance(got, pd.DataFrame), f"`{what}` should return a DataFrame, but it returned {short(got)}.")
    expect.true(list(got.index) == IDS, f"`{what}` should be indexed by `bond_id`, one row per bond in the table's order.")
    missing = set(columns) - set(got.columns)
    expect.true(not missing, f"`{what}` is missing the column(s) {sorted(missing)}.")
    return got, what


@check(
    "risk_table: yields and dirty prices as a buyer pays",
    concept="calc.derivative",
    feedback="A bond's yield, compounded at its own frequency (m = 1 for the euro bonds, 2 for the rest), is the one "
    "that discounts its payments to the clean price plus the accrued interest. `bond_tools.bond_yield` solves for "
    "it once you give it that dirty price and m.",
)
def yields(s):
    got, what = table(s, "risk_table", columns=["yield", "dirty_price"], label="")
    for bond_id in IDS:
        expect.close(got.loc[bond_id, "yield"], REF[bond_id]["y"], kind="rate", what=f'{what}.loc["{bond_id}", "yield"]')
        expect.close(got.loc[bond_id, "dirty_price"], REF[bond_id]["price"], kind="numerical", what=f'{what}.loc["{bond_id}", "dirty_price"]')


@check(
    "risk_table: modified duration from the exact slope",
    concept="calc.chain_rule",
    feedback="Modified duration is -P'(y)/P(y), with P'(y) from the chain rule at each bond's own frequency: m = 1 "
    "for the euro bonds and 2 for the others. Using m = 2 throughout gets every euro bond slightly wrong.",
)
def durations(s):
    got, what = table(s, "risk_table", columns=["modified_duration"], label="")
    for bond_id in IDS:
        expect.close(got.loc[bond_id, "modified_duration"], REF[bond_id]["D"], kind="numerical",
                     what=f'{what}.loc["{bond_id}", "modified_duration"]')


@check(
    "risk_table: convexity from the exact second derivative",
    concept="calc.second_derivative",
    feedback="Convexity is P''(y)/P(y), where P'' sums t (t + 1/m) CF (1 + y/m) to the -m t - 2: the chain rule "
    "applied to the slope. It is positive for every bond, and largest for long bonds with low coupons.",
)
def convexities(s):
    got, what = table(s, "risk_table", columns=["convexity"], label="")
    for bond_id in IDS:
        expect.close(got.loc[bond_id, "convexity"], REF[bond_id]["C"], kind="numerical", what=f'{what}.loc["{bond_id}", "convexity"]')


@check(
    "shock_table at +100 basis points",
    concept="calc.taylor",
    feedback="The proportional change is -D times the shock to first order, plus half C times the shock squared to "
    "second order. The repriced change is P(y + shock) / P(y) - 1, from the full price formula.",
)
def up_100(s):
    got, what = table(s, "shock_table", 0.01, columns=["first_order", "second_order", "repriced"], label=", 0.01")
    want = reference_shock(0.01)
    for bond_id in IDS:
        for column in ("first_order", "second_order", "repriced"):
            expect.close(got.loc[bond_id, column], want.loc[bond_id, column], kind="numerical", what=f'{what}.loc["{bond_id}", "{column}"]')


@check(
    "shock_table for a fall of 200 basis points",
    category="edge",
    concept="calc.second_derivative",
    feedback="A negative shock is a fall in yields and a rise in prices. Convexity adds to the estimate whichever "
    "way yields move, because the shock is squared: the second-order gain is larger than the first-order one.",
)
def down_200(s):
    got, what = table(s, "shock_table", -0.02, columns=["first_order", "second_order", "repriced"], label=", -0.02")
    want = reference_shock(-0.02)
    for bond_id in IDS:
        for column in ("first_order", "second_order", "repriced"):
            expect.close(got.loc[bond_id, column], want.loc[bond_id, column], kind="numerical", what=f'{what}.loc["{bond_id}", "{column}"]')


@check(
    "The second-order estimate beats the first-order one for every bond",
    category="numerical",
    concept="calc.taylor",
    feedback="Adding the curvature term removes the error in the shock squared, leaving one in the shock cubed. "
    "For moderate shocks the second-order column should be closer to the repriced one for every bond.",
)
def better(s):
    for shock in (0.01, -0.01):
        got, what = table(s, "shock_table", shock, columns=["first_order", "second_order", "repriced"], label=f", {shock}")
        worse = [b for b in IDS if abs(got.loc[b, "second_order"] - got.loc[b, "repriced"]) >= abs(got.loc[b, "first_order"] - got.loc[b, "repriced"])]
        expect.true(not worse, f"In `{what}` the second-order estimate is no better than the first-order one for {worse[:3]}.")


@check(
    "needs_repricing: the bonds the column cannot be trusted for",
    concept="calc.taylor",
    feedback="Compare each bond's second-order estimate with its repriced change, and keep the ids whose absolute "
    "gap is above the tolerance, sorted. The list should grow quickly with the size of the shock, and it should be "
    "empty for a small one.",
)
def repricing(s):
    for shock, tolerance in [(0.01, 0.001), (0.02, 0.001), (0.0025, 0.0001), (-0.03, 0.0025)]:
        want = reference_shock(shock)
        expected = sorted(b for b in IDS if abs(want.loc[b, "second_order"] - want.loc[b, "repriced"]) > tolerance)
        expect.equal(list(s.call("needs_repricing", pd.read_csv("bonds.csv"), shock, tolerance)), expected,
                     what=f"needs_repricing(bonds, {shock}, {tolerance})")


@check(
    "WORST_FIRST_ORDER: where duration alone is most wrong",
    concept="calc.second_derivative",
    feedback="At +200 basis points, compare each bond's first-order estimate with its repriced change. The largest "
    "gap belongs to the bond with the most convexity, which is long and pays its coupon once a year.",
)
def worst(s):
    want = reference_shock(0.02)
    expect.equal(s.var("WORST_FIRST_ORDER"), (want["first_order"] - want["repriced"]).abs().idxmax(), what="WORST_FIRST_ORDER")


@check(
    "bonds is not modified",
    category="quality",
    concept="calc.derivative",
    feedback="Build new tables. Adding columns to `bonds`, or sorting it in place, changes the caller's data.",
)
def untouched(s):
    s.expect_no_mutation("risk_table", pd.read_csv("bonds.csv").head(6))
    s.expect_no_mutation("shock_table", pd.read_csv("bonds.csv").head(6), 0.01)
