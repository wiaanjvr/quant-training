import csv
import math
from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect, short

with open("bonds.csv", encoding="utf-8", newline="") as handle:
    BONDS = list(csv.DictReader(handle))
IDS = [row["bond_id"] for row in BONDS]
GILT = (np.array([(108 / 184 + k) / 2 for k in range(40)]), np.array([0.75] * 39 + [100.75]), 2)
GILT_YIELD = 0.036616
SHORT = (np.array([0.2, 0.7, 1.2, 1.7, 2.2]), np.array([1.8125] * 4 + [101.8125]), 2)
EURO = (np.array([0.4 + k for k in range(7)]), np.array([4.25] * 6 + [104.25]), 1)


def by_continuous(yc, times, flows):
    """The price written in the continuously compounded yield: each flow times e to the -y_c t."""
    return sum(f * np.exp(-yc * t) for t, f in zip(times, flows))


def ref_first(y, times, flows, m):
    """Complex-step derivative with respect to y_c: exact, and independent of any chain-rule formula."""
    yc = m * math.log1p(y / m)
    return by_continuous(complex(yc, 1e-30), times, flows).imag / 1e-30


def ref_second(y, times, flows, m):
    yc = m * math.log1p(y / m)
    slope = lambda z: sum(-t * f * np.exp(-z * t) for t, f in zip(times, flows))
    return slope(complex(yc, 1e-30)).imag / 1e-30


def ref_repriced(y, shift, times, flows, m):
    yc = m * math.log1p(y / m)
    return by_continuous(yc + shift, times, flows) - by_continuous(yc, times, flows)


def sensitivities(s, y, bond, label):
    what = f"continuous_sensitivities({y}, times, flows, {bond[2]}) for {label}"
    got = s.call("continuous_sensitivities", y, *bond)
    try:
        first, second = got
    except (TypeError, ValueError):
        expect.true(False, f"`{what}` should return a tuple (first, second), but it returned {short(got)}.")
    return first, second, what


@check(
    "continuous_sensitivities: the first derivative through the chain rule",
    concept="calc.chain_rule",
    feedback="The price depends on y, and y = m(e to the y_c/m, minus 1) depends on y_c, with dy/dy_c = e to the "
    "y_c/m = 1 + y/m. Multiply P'(y) by that inner derivative.",
)
def first(s):
    first_, _, what = sensitivities(s, GILT_YIELD, GILT, "the 2046 gilt")
    expect.close(first_, ref_first(GILT_YIELD, *GILT), kind="closed_form", what=f"{what}[0]")


@check(
    "continuous_sensitivities: the second derivative needs both terms of the chain rule",
    concept="calc.second_derivative",
    feedback="The second derivative of f(g(x)) is f''(g) times g' squared plus f'(g) times g''. Here g'' = (1 + y/m)/m "
    "is not zero, so P'(y) times it belongs in the answer: leaving it out overstates the curvature.",
)
def second(s):
    _, second_, what = sensitivities(s, GILT_YIELD, GILT, "the 2046 gilt")
    expect.close(second_, ref_second(GILT_YIELD, *GILT), kind="closed_form", what=f"{what}[1]")


@check(
    "scenario_repriced: convert, shift, convert back, reprice",
    concept="calc.exp_log",
    feedback="Turn the bond's yield into y_c = m ln(1 + y/m), add the shift, and turn the result back into a yield "
    "with y = m(e to the y_c/m, minus 1) before pricing. The change is the new price minus today's.",
)
def repriced(s):
    for shift in (0.005, -0.01):
        expect.close(s.call("scenario_repriced", GILT_YIELD, shift, *GILT), ref_repriced(GILT_YIELD, shift, *GILT),
                     kind="closed_form", what=f"scenario_repriced(GILT_YIELD, {shift}, *gilt)")


@check(
    "scenario_estimate: the second-order Taylor estimate in y_c",
    concept="calc.taylor",
    feedback="The estimate is the first derivative times the shift plus half the second derivative times the shift "
    "squared, with both derivatives taken with respect to y_c.",
)
def estimate(s):
    for shift in (0.005, -0.0125):
        want = ref_first(GILT_YIELD, *GILT) * shift + 0.5 * ref_second(GILT_YIELD, *GILT) * shift**2
        expect.close(s.call("scenario_estimate", GILT_YIELD, shift, *GILT), want, kind="closed_form",
                     what=f"scenario_estimate(GILT_YIELD, {shift}, *gilt)")


@check(
    "The estimate's error shrinks with the cube of the shift",
    category="numerical",
    concept="calc.taylor",
    feedback="A second-order estimate leaves out the term in the shift cubed, so halving the shift from 100 to 50 "
    "basis points should divide its gap from the repricing by about eight.",
)
def scaling(s):
    gaps = [abs(s.call("scenario_estimate", GILT_YIELD, shift, *GILT) - s.call("scenario_repriced", GILT_YIELD, shift, *GILT))
            for shift in (0.01, 0.005)]
    ratio = gaps[0] / gaps[1]
    expect.true(7.0 < ratio < 9.0, f"Halving the shift divided the gap by {ratio:.2f}, not about 8.")


@check(
    "scenario_table: all sixty-four bonds at +50 basis points",
    concept="calc.taylor",
    feedback="Price each bond at the yield of its dirty price (clean plus accrued), then divide the estimated and "
    "repriced changes by that price. Every bond uses its own m, and the same shift in y_c.",
)
def every_bond(s):
    got = s.call("scenario_table", pd.read_csv("bonds.csv"), 0.005)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == IDS and {"estimate", "repriced"} <= set(got.columns),
                "`scenario_table(bonds, 0.005)` should be a DataFrame indexed by `bond_id` in the table's order, with "
                "columns 'estimate' and 'repriced'.")
    for row in BONDS:
        m = int(row["coupons_per_year"])
        times, flows, accrued = _schedule(row)
        y = brentq(lambda z: by_continuous(m * math.log1p(z / m), times, flows) - (float(row["clean_price"]) + accrued),
                   -0.999 * m, 1e4, xtol=1e-15)
        value = by_continuous(m * math.log1p(y / m), times, flows)
        expect.close(got.loc[row["bond_id"], "repriced"], ref_repriced(y, 0.005, times, flows, m) / value, kind="numerical",
                     what=f'scenario_table(bonds, 0.005).loc["{row["bond_id"]}", "repriced"]')
        est = (ref_first(y, times, flows, m) * 0.005 + 0.5 * ref_second(y, times, flows, m) * 0.005**2) / value
        expect.close(got.loc[row["bond_id"], "estimate"], est, kind="numerical",
                     what=f'scenario_table(bonds, 0.005).loc["{row["bond_id"]}", "estimate"]')


def _months_back(day, months):
    total = day.year * 12 + day.month - 1 - months
    return date(total // 12, total % 12 + 1, day.day)


def _schedule(row):
    m = int(row["coupons_per_year"])
    step = 12 // m
    maturity, settle = date.fromisoformat(row["maturity_date"]), date.fromisoformat(row["price_date"])
    following = maturity
    while _months_back(following, step) > settle:
        following = _months_back(following, step)
    previous = _months_back(following, step)
    w = (following - settle).days / (following - previous).days
    count = 1 + (maturity.year * 12 + maturity.month - following.year * 12 - following.month) // step
    coupon = 100 * float(row["coupon_rate"]) / m
    flows = [coupon] * count
    flows[-1] += 100
    return np.array([(w + k) / m for k in range(count)]), np.array(flows), coupon * (1 - w)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.chain_rule",
    feedback="A hidden case is an annual bond and a zero-coupon bond. The inner derivative 1 + y/m depends on the "
    "bond's own m, and for a single payment at t the first derivative is exactly -t times the price and the "
    "second exactly t squared times the price.",
)
def annual_and_zero(s):
    for bond, y, label in [(EURO, 0.045, "an annual bond"), ((np.array([7.5]), np.array([100.0]), 2), 0.05, "a zero-coupon bond")]:
        first_, second_, what = sensitivities(s, y, bond, label)
        expect.close(first_, ref_first(y, *bond), kind="closed_form", what=f"{what}[0]")
        expect.close(second_, ref_second(y, *bond), kind="closed_form", what=f"{what}[1]")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.second_derivative",
    feedback="A hidden case is a short bond, where the price's slope is large relative to its curvature. The term "
    "P'(y) times the inner second derivative is then a fifth of the answer, so the second-order chain rule must be "
    "complete.",
)
def short_bond(s):
    _, second_, what = sensitivities(s, 0.0355, SHORT, "a short bond")
    expect.close(second_, ref_second(0.0355, *SHORT), kind="closed_form", what=f"{what}[1]")
    expect.close(s.call("scenario_estimate", 0.0355, 0.01, *SHORT),
                 ref_first(0.0355, *SHORT) * 0.01 + 0.5 * ref_second(0.0355, *SHORT) * 1e-4, kind="closed_form",
                 what="scenario_estimate(..., 0.01, ...) for a short bond")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="calc.exp_log",
    feedback="A hidden case shifts yields down and by nothing at all. A fall in y_c raises the price, the convexity "
    "term adds to the gain, and a shift of zero changes nothing in either function.",
)
def falls(s):
    for shift in (-0.02, 0.0):
        expect.close(s.call("scenario_repriced", 0.045, shift, *EURO), ref_repriced(0.045, shift, *EURO), kind="closed_form",
                     what=f"scenario_repriced(0.045, {shift}, ...)")
        want = ref_first(0.045, *EURO) * shift + 0.5 * ref_second(0.045, *EURO) * shift**2
        expect.close(s.call("scenario_estimate", 0.045, shift, *EURO), want, kind="closed_form", what=f"scenario_estimate(0.045, {shift}, ...)")
