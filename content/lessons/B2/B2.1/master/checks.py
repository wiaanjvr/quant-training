import csv
import math
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import CheckFailed, check, expect, short

with open("bonds.csv", encoding="utf-8", newline="") as handle:
    BONDS = list(csv.DictReader(handle))


def months_back(day, months):
    total = day.year * 12 + day.month - 1 - months
    return date(total // 12, total % 12 + 1, day.day)   # every maturity in the list falls on the 1st or 15th


def reference_schedule(row):
    """The bond's remaining payments, built with the standard library only (independent of bond_schedule.py)."""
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
    times = [(w + k) / m for k in range(count)]
    flows = [coupon] * count
    flows[-1] += 100
    return np.array(times), np.array(flows), coupon * (1 - w), m


def price(y, times, flows, m):
    return math.fsum(f * math.exp(-m * t * math.log1p(y / m)) for t, f in zip(times, flows))


def solve(target, times, flows, m):
    return brentq(lambda y: price(y, times, flows, m) - target, -0.999 * m, 10_000.0, xtol=1e-15)


REFERENCE = {}
for _row in BONDS:
    _t, _f, _acc, _m = reference_schedule(_row)
    _y = solve(float(_row["clean_price"]) + _acc, _t, _f, _m)
    REFERENCE[_row["bond_id"]] = (_row["currency"], _y, _m * math.log1p(_y / _m), _t, _f, _acc, _m)

BY_ID = {row["bond_id"]: row for row in BONDS}


def yield_of(s, target, times, flows, m, label):
    what = f"yield_from_price({label})"
    expect.close(s.call("yield_from_price", target, times, flows, m), solve(target, times, flows, m), kind="rate", what=what)


@check(
    "dirty_price discounts each payment at the bond's own frequency",
    concept="calc.functions",
    feedback="Each flow is worth its amount times (1 + y/m) to the power -m t today, where m t counts coupon "
    "periods to the payment; the price is the sum. A euro bond has m = 1, the others m = 2.",
)
def pricing(s):
    for bond_id, y in [("VHB035", 0.04), ("VHB004", 0.031), ("VHB054", 0.11)]:
        currency, _, _, times, flows, _, m = REFERENCE[bond_id]
        expect.close(s.call("dirty_price", y, times, flows, m), price(y, times, flows, m), kind="closed_form",
                     what=f"dirty_price({y}, times, flows, {m}) for {bond_id}")


@check(
    "At a zero yield the price is the sum of the payments; outside the domain there is no price",
    category="edge",
    concept="calc.limits",
    feedback="At y = 0 nothing is discounted, so the price is the plain sum of the flows. At y = -m the "
    "discount factor's base, 1 + y/m, is zero, and below it negative: raise `ValueError` for any yield at or "
    "below -m, and for a price that is not positive in `yield_from_price`.",
)
def edges(s):
    currency, _, _, times, flows, _, m = REFERENCE["VHB021"]
    expect.close(s.call("dirty_price", 0.0, times, flows, m), float(flows.sum()), kind="closed_form",
                 what="dirty_price(0.0, times, flows, 2) for VHB021")
    expect.raises(ValueError, s.fn("dirty_price"), -2.0, times, flows, 2, what="dirty_price(-2.0, times, flows, 2)")
    expect.raises(ValueError, s.fn("dirty_price"), -1.5, times, flows, 1, what="dirty_price(-1.5, times, flows, 1)")
    expect.raises(ValueError, s.fn("yield_from_price"), 0.0, times, flows, 2, what="yield_from_price(0.0, times, flows, 2)")


@check(
    "yield_from_price recovers the yield that produced a price",
    concept="calc.limits",
    feedback="The price is continuous and strictly decreasing in the yield, so an interval on which price minus "
    "target changes sign contains exactly one yield. Hand `brentq` a lambda of the yield and such an interval.",
)
def round_trip(s):
    for bond_id, y in [("VHB035", 0.05), ("VHB010", 0.03), ("VHB022", 0.075)]:
        _, _, _, times, flows, _, m = REFERENCE[bond_id]
        yield_of(s, price(y, times, flows, m), times, flows, m, f"price at {y:.1%} for {bond_id}")


@check(
    "bond_yields: all sixty-four bonds, priced as a buyer pays for them",
    concept="calc.functions",
    feedback="A buyer pays the clean price plus the accrued interest that `schedule` returns, and the yield is "
    "the one that discounts the payments to that dirty price. Priced off the clean price alone, a yield can be "
    "out by more than a percentage point. Keep one row per bond, indexed by `bond_id` in the table's order.",
)
def all_bonds(s):
    table = s.call("bond_yields", pd.read_csv("bonds.csv"))
    expect.true(isinstance(table, pd.DataFrame), f"`bond_yields(bonds)` should return a DataFrame, but it returned {short(table)}.")
    expect.true(list(table.index) == [row["bond_id"] for row in BONDS],
                "`bond_yields(bonds)` should be indexed by `bond_id`, one row per bond in the order of the table.")
    missing = {"currency", "yield", "continuous_yield"} - set(table.columns)
    expect.true(not missing, f"`bond_yields(bonds)` is missing the column(s) {sorted(missing)}.")
    for bond_id, (currency, y, _, _, _, _, _) in REFERENCE.items():
        expect.true(table.loc[bond_id, "currency"] == currency, f"`bond_yields(bonds)` gives {bond_id} the wrong currency.")
        expect.close(table.loc[bond_id, "yield"], y, kind="rate", what=f'bond_yields(bonds).loc["{bond_id}", "yield"]')


@check(
    "continuous_yield converts a yield from any frequency",
    concept="calc.exp_log",
    feedback="A yield y compounded m times a year grows money by (1 + y/m) to the m in a year; the continuous rate "
    "with the same growth is m ln(1 + y/m). At m = 1 that is ln(1 + y).",
)
def conversion(s):
    for y, m in [(0.04, 1), (0.04, 2), (0.0943, 2), (-0.005, 1)]:
        expect.close(s.call("continuous_yield", y, m), m * math.log1p(y / m), kind="closed_form", what=f"continuous_yield({y}, {m})")


@check(
    "Every bond is converted from its own frequency",
    concept="calc.exp_log",
    feedback="The euro bonds compound once a year and the others twice. Convert each yield with its own bond's "
    "frequency: a 3% euro yield treated as semi-annual comes out about two basis points too high on the "
    "continuous scale.",
)
def own_frequency(s):
    table = s.call("bond_yields", pd.read_csv("bonds.csv"))
    for bond_id in ("VHB001", "VHB006", "VHB016", "VHB022", "VHB054"):
        expect.close(table.loc[bond_id, "continuous_yield"], REFERENCE[bond_id][2], kind="rate",
                     what=f'bond_yields(bonds).loc["{bond_id}", "continuous_yield"]')


@check(
    "bonds is not modified",
    category="quality",
    concept="calc.functions",
    feedback="Build a new table for the result. Adding columns to `bonds`, or sorting it in place, changes the "
    "caller's data.",
)
def untouched(s):
    s.expect_no_mutation("bond_yields", pd.read_csv("bonds.csv").head(8))


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.limits",
    feedback="A hidden case prices a bond above the plain sum of its payments, which only a negative yield can "
    "do: at y = 0 the price is the sum of the flows. The domain runs all the way down to -m, and the search "
    "interval must reach below zero.",
)
def negative_yield(s):
    times, flows = np.array([0.5, 1.0]), np.array([0.5, 100.5])
    yield_of(s, 102.0, times, flows, 2, "102.0, [0.5, 1.0], [0.5, 100.5], 2")
    times, flows = np.array([0.4, 1.4, 2.4]), np.array([0.25, 0.25, 100.25])
    yield_of(s, 101.75, times, flows, 1, "101.75, three annual payments, 1")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.limits",
    feedback="A hidden case is a bond in distress, priced at a few per cent of its face, whose yield is above "
    "100%. As the yield grows the price only tends to zero, so the top of the search interval must be far above "
    "any yield you would expect, not a round guess such as 50%.",
)
def distressed(s):
    times, flows = np.array([5.0]), np.array([100.0])
    yield_of(s, 1.0, times, flows, 2, "1.0, [5.0], [100.0], 2")
    times, flows = np.array([0.25 + k / 2 for k in range(6)]), np.array([4.0] * 5 + [104.0])
    yield_of(s, 20.0, times, flows, 2, "20.0, a three-year 8% bond, 2")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="calc.exp_log",
    feedback="A hidden case is a zero-coupon bond, one payment of 100, whose yield has a closed form: "
    "m((100 / price) to the power 1 / (m t), minus 1). Your search must agree with it, and with the long bonds "
    "whose prices near y = -m are astronomically large but finite.",
)
def zero_coupon(s):
    for t, p, m in [(10.0, 67.5, 2), (2.5, 95.0, 1), (30.0, 22.0, 2)]:
        expect.close(s.call("yield_from_price", p, np.array([t]), np.array([100.0]), m), m * ((100 / p) ** (1 / (m * t)) - 1),
                     kind="rate", what=f"yield_from_price({p}, [{t}], [100.0], {m})")
