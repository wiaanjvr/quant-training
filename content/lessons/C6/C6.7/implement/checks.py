import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
CLOSES = PRICES.pivot(index="date", columns="ticker", values="close")
VOLUMES = PRICES.pivot(index="date", columns="ticker", values="volume")
SECTORS = pd.read_csv("securities.csv").set_index("ticker")["sector"]
_h = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
PILLAY = _h[_h["client_id"] == "C034"].groupby("ticker")["quantity"].sum()
VALUES = CLOSES.iloc[-1][PILLAY.index] * PILLAY
RETURNS = CLOSES[PILLAY.index].pct_change().iloc[1:]


def ref_conc(values, n, groups=None):
    total = sum(values.values)
    w = {k: v / total for k, v in values.items()}
    if groups is not None:
        g = {}
        for k, v in w.items():
            g[groups[k]] = g.get(groups[k], 0.0) + v
        w = g
    hhi = sum(x * x for x in w.values())
    return hhi, 1 / hhi, sum(sorted(w.values(), reverse=True)[:n])


def ref_lvar(values, days, cov, c):
    """Day by day, holding by holding, with explicit sums (no matrix algebra)."""
    names = list(values.index)
    total = 0.0
    for k in range(1, int(max(days[n] for n in names)) + 1):
        x = {n: values[n] * max(0.0, (days[n] - k + 1) / days[n]) for n in names}
        total += sum(x[a] * x[b] * cov.at[a, b] for a in names for b in names)
    return stats.norm.ppf(c) * math.sqrt(total)


@check("The Pillay trust's concentration, by holding and by sector", concept="risk.concentration",
       feedback="Weights are values over the total; HHI is the sum of squared weights, its inverse the effective number, "
       "and the top share the sum of the n largest weights. With groups, add the weights within each group first.")
def pillay(s):
    for groups, label in ((None, "values"), (SECTORS, "values, groups=sectors")):
        got = s.call("concentration", VALUES, 3, groups) if groups is not None else s.call("concentration", VALUES)
        expect.true(isinstance(got, dict) and {"hhi", "effective_number", "top_share"} <= set(got),
                    f"`concentration({label})` should return a dict with hhi, effective_number and top_share; it returned {short(got)}.")
        hhi, eff, top = ref_conc(VALUES, 3, SECTORS if groups is not None else None)
        expect.close(float(got["hhi"]), hhi, rel=1e-9, what=f'concentration({label})["hhi"]')
        expect.close(float(got["effective_number"]), eff, rel=1e-9, what=f'concentration({label})["effective_number"]')
        expect.close(float(got["top_share"]), top, rel=1e-9, what=f'concentration({label})["top_share"]')


@check("Equal weights and a single holding", category="edge", concept="port.effective_bets",
       feedback="Five equal holdings make exactly five effective holdings; one holding makes one. A top share larger than "
       "the number of holdings is all of them.")
def extremes(s):
    got = s.call("concentration", pd.Series({"A": 2.0, "B": 2.0, "C": 2.0, "D": 2.0, "E": 2.0}), 2)
    expect.close(float(got["effective_number"]), 5.0, rel=1e-12, what="concentration(five equal holdings, 2)['effective_number']")
    expect.close(float(got["top_share"]), 0.4, rel=1e-12, what="concentration(five equal holdings, 2)['top_share']")
    got = s.call("concentration", pd.Series({"ONLY": 7_500_000.0}), 3)
    expect.close(float(got["hhi"]), 1.0, rel=1e-12, what="concentration(one holding, 3)['hhi']")
    expect.close(float(got["top_share"]), 1.0, rel=1e-12, what="concentration(one holding, 3)['top_share']")


@check("Days to liquidate: C1.3's rule", concept="risk.liquidity_horizon",
       feedback="ADV is the mean of the last 20 daily volumes; the desk sells at most participation x ADV a day; a partial "
       "day counts as a whole one (math.ceil). Return an int.")
def days(s):
    for t in ("WRW", "AVP", "SRR"):
        got = s.call("days_to_liquidate", float(PILLAY[t]), VOLUMES[t])
        expect.is_type(got, (int, np.integer), what=f"days_to_liquidate(quantity of {t}, volumes of {t})")
        expect.equal(int(got), math.ceil(PILLAY[t] / (0.2 * VOLUMES[t].iloc[-20:].mean())), what=f"days_to_liquidate({t})")
    vols = pd.Series([1000.0] * 30)
    expect.equal(int(s.call("days_to_liquidate", 2000, vols, 0.2)), 10, what="days_to_liquidate(2000, 30 days of 1,000, 0.2)")
    expect.equal(int(s.call("days_to_liquidate", 2001, vols, 0.2)), 11, what="days_to_liquidate(2001, 30 days of 1,000, 0.2)")
    expect.equal(int(s.call("days_to_liquidate", 2000, vols, 0.1)), 20, what="days_to_liquidate(2000, 30 days of 1,000, 0.1)")


@check("The cost of the sale", concept="fin.trading_costs",
       feedback="Half the spread (spread_bps / 10,000 / 2) on the whole value, plus daily volatility x sqrt(quantity / (days "
       "x ADV)) on the whole value: each day's slice pays the square-root impact of its own size.")
def cost(s):
    expect.close(float(s.call("sale_cost", 1_000_000, 50_000, 5, 40_000, 20.0, 0.02)),
                 1_000_000 * (0.001 + 0.02 * math.sqrt(0.25)), rel=1e-12, what="sale_cost(1_000_000, 50_000, 5, 40_000, 20.0, 0.02)")
    expect.close(float(s.call("sale_cost", 3_000_000, 10_000, 1, 1_000_000, 4.0, 0.015)),
                 3_000_000 * (0.0002 + 0.015 * math.sqrt(0.01)), rel=1e-12, what="sale_cost(3_000_000, 10_000, 1, 1_000_000, 4.0, 0.015)")


@check("One holding: the closed form", concept="risk.liquidity_horizon",
       feedback="Sold in equal slices over d days, the variance is sigma^2 V^2 (1 + ((d-1)/d)^2 + ... + (1/d)^2), so the VaR "
       "is z sigma V sqrt((d + 1)(2d + 1) / (6d)). With d = 1 it is the 1-day VaR.")
def closed_form(s):
    cov = pd.DataFrame([[0.02 ** 2]], index=["X"], columns=["X"])
    for d in (1, 7, 116):
        got = s.call("liquidation_var", pd.Series({"X": 5_000_000.0}), pd.Series({"X": d}), cov, 0.99)
        expect.close(float(got), stats.norm.ppf(0.99) * 0.02 * 5e6 * math.sqrt((d + 1) * (2 * d + 1) / (6 * d)), rel=1e-9,
                     what=f"liquidation_var(one holding of 5,000,000, {d} days, daily vol 0.02, 0.99)")


@check("The Pillay trust's liquidation VaR", concept="risk.liquidity_horizon",
       feedback="Each day's exposures x_k = V x max(0, (d - k + 1) / d), matched to the covariance by name; add x_k' S x_k "
       "over every day until the slowest holding is sold, then z times the square root.")
def pillay_lvar(s):
    days = pd.Series({t: math.ceil(PILLAY[t] / (0.2 * VOLUMES[t].iloc[-20:].mean())) for t in PILLAY.index})
    cov = RETURNS.cov()
    got = s.call("liquidation_var", VALUES, days.iloc[::-1], cov.iloc[::-1, ::-1], 0.99)
    expect.close(float(got), ref_lvar(VALUES, days, cov, 0.99), rel=1e-9, what="liquidation_var(pillay_values, days, cov, 0.99)")
    one = s.call("liquidation_var", VALUES, days * 0 + 1, cov, 0.95)
    expect.close(float(one), ref_lvar(VALUES, days * 0 + 1, cov, 0.95), rel=1e-9, what="liquidation_var(values, every day 1, cov, 0.95)")


@check("The liquidity profile, with a holding that cannot be sold", category="edge", concept="fin.liquidity",
       feedback="Within D days a holding has sold min(1, D / d) of itself. A holding with no days (NaN) is never sold but "
       "still counts in the total, so the profile never reaches 100%.")
def profile(s):
    values = pd.Series({"A": 600.0, "B": 300.0, "PRIVATE": 100.0})
    days = pd.Series({"A": 10, "B": 1, "PRIVATE": np.nan})
    got = s.call("liquidity_profile", values, days, [1, 5, 10, 63])
    expect.true(isinstance(got, pd.Series) and list(got.index) == [1, 5, 10, 63],
                f"`liquidity_profile(...)` should be a Series indexed by the horizons; it is {short(got)}.")
    expect.seq_close(list(got), [0.36, 0.60, 0.90, 0.90], tol=1e-12, what="liquidity_profile(values, days, [1, 5, 10, 63])")


@check("Nothing it is given changes", category="quality", concept="ds.pandas_groupby",
       feedback="Group, reindex and align copies; the values, days, volumes and covariance must come back unchanged.")
def no_mutation(s):
    s.expect_no_mutation("concentration", VALUES.copy(), 3, SECTORS.copy())
    s.expect_no_mutation("liquidation_var", VALUES.copy(), pd.Series(3, index=VALUES.index), RETURNS.cov(), 0.99)
