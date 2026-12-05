import math

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qcheck import check, expect, short

SHEET = pd.read_csv("term_sheet.csv")
SHARES = 1_500_000
PRICES = np.array([0.0, 10.0, 24.0, 30.0, 32.0, 38.07, 45.0, 48.0, 60.0, 100.0])


def ref_values(sheet, shares, prices):
    out = {"unhedged": shares * prices}
    for name in dict.fromkeys(sheet["structure"]):
        legs = sheet[sheet["structure"] == name]
        v = prices.copy()
        for r in legs.itertuples():
            v = v + r.quantity * (np.maximum(prices - r.strike, 0) if r.kind == "call" else np.maximum(r.strike - prices, 0))
        out[name] = shares * v - shares * float((legs["quantity"] * legs["premium"]).sum())
    return out


def ref_summary(sheet, shares):
    out = {}
    for name in dict.fromkeys(sheet["structure"]):
        legs = sheet[sheet["structure"] == name]
        grid = np.array(sorted({0.0, *legs["strike"].astype(float)}))
        vals = ref_values(legs, shares, grid)[name]
        far = ref_values(legs, shares, np.array([grid[-1] + 1.0]))[name][0] - vals[-1]
        out[name] = (round(shares * float((legs["quantity"] * legs["premium"]).sum()), 2),
                     -math.inf if far < -1e-6 else float(vals.min()), math.inf if far > 1e-6 else float(vals.max()))
    return out


def values(s, sheet):
    got = s.call("structure_values", sheet, SHARES, PRICES)
    expect.true(isinstance(got, pd.DataFrame), f"`structure_values(...)` should return a DataFrame; it returned {short(got)}.")
    return got


def summary(s, sheet):
    got = s.call("structure_summary", sheet, SHARES)
    expect.true(isinstance(got, pd.DataFrame) and all(c in got.columns for c in ("net_premium", "floor", "cap")),
                f"`structure_summary(...)` should return a DataFrame with the columns net_premium, floor and cap; it returned {short(got)}.")
    return got


def close_or_inf(actual, expected, what):
    if math.isinf(expected):
        expect.true(actual is not None and math.isinf(float(actual)) and (float(actual) > 0) == (expected > 0),
                    f"`{what}` should be {expected}, because the value has no limit in that direction; it gave {short(actual)}.")
    else:
        expect.close(actual, expected, kind="money", what=what)


@check("Values at expiry, shares alone and with each structure", concept="deriv.option_strategies",
       feedback="Value each structure as the shares plus its options at that price, times the shares, less its net premium "
       "(the sum of quantity x premium, times the shares). Columns: 'unhedged' first, then the structures in file order.")
def table(s):
    got = values(s, SHEET)
    want = ref_values(SHEET, SHARES, PRICES)
    expect.equal(list(got.columns), list(want), what="list(structure_values(...).columns)")
    expect.seq_close(got.index, list(PRICES), tol=1e-12, what="structure_values(...).index")
    expect.equal(got.index.name, "price", what="structure_values(...).index.name")
    for name, col in want.items():
        expect.seq_close(got[name], list(col), tol=0.005, what=f"structure_values(...)['{name}']")


@check("The net premium of each structure", concept="deriv.option_strategies",
       feedback="Net premium = shares x the sum over the structure's legs of quantity x premium. A short leg has a "
       "negative quantity, so its premium reduces what the family pays; a negative total means the family receives money.")
def premiums(s):
    got = summary(s, SHEET)
    want = ref_summary(SHEET, SHARES)
    expect.equal(list(got.index), list(want), what="list(structure_summary(...).index)")
    for name, (net, _, _) in want.items():
        expect.close(got.loc[name, "net_premium"], net, kind="money", what=f"structure_summary(...).loc['{name}', 'net_premium']")


@check("Floors and caps on the bank's three structures", concept="deriv.option_strategies",
       feedback="Between strikes the value is a straight line, so its lowest and highest points are at a price of zero or at "
       "a strike. Above the highest strike it keeps rising if 1 plus the call quantities is positive: then there is no cap.")
def floors(s):
    got = summary(s, SHEET)
    for name, (_, floor, cap) in ref_summary(SHEET, SHARES).items():
        close_or_inf(got.loc[name, "floor"], floor, f"structure_summary(...).loc['{name}', 'floor']")
        close_or_inf(got.loc[name, "cap"], cap, f"structure_summary(...).loc['{name}', 'cap']")


@check("Other structures: covered call, put spread, ratio call", category="edge", concept="deriv.option_payoffs",
       feedback="Your summary must work on any term sheet. A covered call's floor is the premium it received, at a price of "
       "zero. Selling two calls against each share makes the value fall without limit above the strike: a floor of -inf.")
def others(s):
    other = pd.DataFrame([
        {"structure": "covered call", "kind": "call", "strike": 48.0, "quantity": -1, "premium": 7.37},
        {"structure": "put spread", "kind": "put", "strike": 32.0, "quantity": 1, "premium": 6.68},
        {"structure": "put spread", "kind": "put", "strike": 24.0, "quantity": -1, "premium": 3.66},
        {"structure": "ratio call", "kind": "call", "strike": 48.0, "quantity": -2, "premium": 7.37},
        {"structure": "ratio call", "kind": "put", "strike": 30.0, "quantity": 1, "premium": 5.83},
    ])
    got = summary(s, other)
    for name, (net, floor, cap) in ref_summary(other, SHARES).items():
        expect.close(got.loc[name, "net_premium"], net, kind="money", what=f"structure_summary(other).loc['{name}', 'net_premium']")
        close_or_inf(got.loc[name, "floor"], floor, f"structure_summary(other).loc['{name}', 'floor']")
        close_or_inf(got.loc[name, "cap"], cap, f"structure_summary(other).loc['{name}', 'cap']")
    got = values(s, other)
    for name, col in ref_values(other, SHARES, PRICES).items():
        expect.seq_close(got[name], list(col), tol=0.005, what=f"structure_values(other, ...)['{name}']")


@check("The term sheet is not changed", category="edge", concept="deriv.option_strategies",
       feedback="Group or filter the term sheet into new objects; do not add columns to it or sort it in place.")
def untouched(s):
    s.expect_no_mutation("structure_summary", SHEET.copy(), SHARES)
    s.expect_no_mutation("structure_values", SHEET.copy(), SHARES, PRICES.copy())


@check("The profit diagram", concept="deriv.option_payoffs",
       feedback="Draw one matplotlib figure with a line for the unhedged shares and one for each of the three structures, "
       "against share prices from 0 to 80, and give it a title.")
def chart(s):
    figures = [plt.figure(n) for n in plt.get_fignums()]
    expect.true(figures, "There is no matplotlib figure. Draw the profit diagram with matplotlib.")
    from qcheck import chart_title
    ax = next((a for f in figures for a in f.axes if len(a.lines) >= 4), None)
    expect.true(ax is not None, "No chart has four lines: one for the unhedged shares and one for each structure.")
    expect.true(bool(chart_title(ax).strip()), "Give the profit diagram a title.")
    xs = np.concatenate([np.asarray(line.get_xdata(), dtype=float) for line in ax.lines])
    expect.true(xs.min() <= 1 and xs.max() >= 79, "Plot the share price from 0 to 80, so that every floor and cap is visible.")


@check("The unhedged column is the shares alone", category="edge", concept="deriv.option_payoffs",
       feedback="'unhedged' is the shares and nothing else: the share count times each price, with no premium.")
def unhedged(s):
    got = values(s, SHEET)
    expect.seq_close(got["unhedged"], list(SHARES * PRICES), tol=1e-6, what="structure_values(...)['unhedged']")
