import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PRICES = pd.read_csv("prices.csv", parse_dates=["date"])
FX = pd.read_csv("fx_rates.csv", parse_dates=["date"])
HOLD = pd.read_csv("holdings.csv").merge(pd.read_csv("accounts.csv"), on="account_id")
FIELDS = {"value": "number", "day95_historical": "number", "day95_parametric": "number", "day99_historical": "number",
          "day99_parametric": "number", "month95_historical": "number", "month95_parametric": "number",
          "month95_historical_usd": "number", "month95_parametric_usd": "number", "day99_last_year": "number",
          "reason": ("fat tails", "the mean", "different windows")}


def positions_of(client):
    h = HOLD[HOLD["client_id"] == client]
    return h.groupby(["ticker", "currency"], as_index=False)["quantity"].sum()


def reference(positions, base):
    """Independent conversion: look each rate up by (date, currency) rather than pivoting."""
    rate = {(d, c): u for d, c, u in FX[["date", "currency", "usd_per_unit"]].itertuples(index=False)}
    dates = sorted(PRICES["date"].unique())
    close = {(d, t): p for d, t, p in PRICES[["date", "ticker", "close"]].itertuples(index=False)}

    def usd(d, c):
        return 1.0 if c == "USD" else rate[(d, c)]

    table = {}
    for t, c in zip(positions["ticker"], positions["currency"]):
        table[t] = [close[(d, t)] * usd(d, c) / usd(d, base) for d in dates]
    frame = pd.DataFrame(table, index=pd.DatetimeIndex(dates))
    returns = frame.iloc[1:].to_numpy() / frame.iloc[:-1].to_numpy() - 1
    values = frame.iloc[-1].to_numpy() * positions["quantity"].to_numpy()
    return pd.DataFrame(returns, index=frame.index[1:], columns=frame.columns), pd.Series(values, index=frame.columns)


def agrees(s, positions, base, label):
    got = s.call("base_returns", positions, PRICES, FX, base)
    expect.true(isinstance(got, tuple) and len(got) == 2 and isinstance(got[0], pd.DataFrame) and isinstance(got[1], pd.Series),
                f"`base_returns({label})` should return a tuple (returns DataFrame, values Series); it returned {short(got)}.")
    returns, values = got
    ref_r, ref_v = reference(positions, base)
    expect.true(set(returns.columns) == set(ref_r.columns) and len(returns) == len(ref_r),
                f"`base_returns({label})[0]` should have one column per ticker and {len(ref_r)} rows (every date but the "
                f"first); it has columns {list(returns.columns)[:5]}... and {len(returns)} rows.")
    for t in ref_r.columns:
        a, e = np.asarray(returns[t], dtype=float), ref_r[t].to_numpy()
        worst = int(np.argmax(np.abs(a - e)))
        expect.close(a[worst], e[worst], rel=1e-9, tol=1e-12, what=f"base_returns({label})[0]['{t}'] on {ref_r.index[worst].date()}")
        expect.close(float(values[t]), float(ref_v[t]), rel=1e-9, what=f"base_returns({label})[1]['{t}']")


def family():
    r, v = reference(positions_of("C022"), "USD")
    w = v / v.sum()
    p = r.to_numpy() @ w.to_numpy()
    return p, float(v.sum())


@check("The family's holdings in US dollars", concept="risk.historical_var",
       feedback="Convert each close to the base currency with the same day's rates (usd_per_unit of the listing currency over "
       "that of the base; USD is 1) before taking returns; value each holding at the last date's converted close.")
def usd_base(s):
    agrees(s, positions_of("C022"), "USD", "family_positions, prices, fx_rates, 'USD'")


@check("Another base currency", category="edge", concept="risk.var_definition",
       feedback="For a base other than USD, divide by the base currency's own usd_per_unit on the same date: a pound-based "
       "family's dollar shares move with the dollar against the pound.")
def gbp_base(s):
    agrees(s, positions_of("C004"), "GBP", "a sterling client's positions, prices, fx_rates, 'GBP'")


@check("A rand-based family", category="edge", concept="risk.var_definition",
       feedback="For a rand base, every holding, including the rand-listed ones, is converted with usd_per_unit of its own "
       "currency over that of ZAR on the same date; a rand share's rand return is its local return.")
def zar_base(s):
    agrees(s, positions_of("C023"), "ZAR", "a rand client's positions, prices, fx_rates, 'ZAR'")


@check("FINDINGS: one day", concept="risk.parametric_var",
       feedback="Today's weights held constant; historical VaR is minus the (1 - c) quantile of the 782 portfolio returns; "
       "parametric is z x sample standard deviation, zero mean. The last-year figure uses the last 261 returns.")
def findings_day(s):
    found = s.findings(FIELDS)
    p, total = family()
    expect.close(found["value"], total, rel=1e-9, what='FINDINGS["value"]')
    for c in (0.95, 0.99):
        key = f"day{round(c * 100)}"
        expect.close(found[f"{key}_historical"], -np.quantile(p, 1 - c), rel=1e-9, what=f'FINDINGS["{key}_historical"]')
        expect.close(found[f"{key}_parametric"], stats.norm.ppf(c) * p.std(ddof=1), rel=1e-9,
                     what=f'FINDINGS["{key}_parametric"]')
    expect.close(found["day99_last_year"], -np.quantile(p[-261:], 0.01), rel=1e-9, what='FINDINGS["day99_last_year"]')


@check("FINDINGS: one month, in fractions and in dollars", concept="risk.var_scaling",
       feedback="The historical monthly figure comes from the 762 overlapping compounded 21-day returns, not from scaling; "
       "the parametric one is z x sigma x sqrt(21); money is the fraction times the family's total value.")
def findings_month(s):
    found = s.findings(FIELDS)
    p, total = family()
    g = np.cumprod(np.r_[1.0, 1 + p])
    month = g[21:] / g[:-21] - 1
    hist, par = -np.quantile(month, 0.05), stats.norm.ppf(0.95) * p.std(ddof=1) * math.sqrt(21)
    expect.close(found["month95_historical"], hist, rel=1e-9, what='FINDINGS["month95_historical"]')
    expect.close(found["month95_parametric"], par, rel=1e-9, what='FINDINGS["month95_parametric"]')
    expect.close(found["month95_historical_usd"], hist * total, rel=1e-9, what='FINDINGS["month95_historical_usd"]')
    expect.close(found["month95_parametric_usd"], par * total, rel=1e-9, what='FINDINGS["month95_parametric_usd"]')


@check("Why the methods disagree", concept="prob.fat_tails",
       feedback="Neither figure uses the mean, and both use the same 782 days. A distribution with more quiet days and more "
       "extreme days than a normal of the same volatility puts the normal above history at 95% and below it at 99%.")
def reason(s):
    expect.true(s.findings(FIELDS)["reason"] == "fat tails", 'FINDINGS["reason"]: what can make the order flip between 95% and 99%?')


@check("The inputs are left as they were", category="quality", concept="risk.historical_var",
       feedback="Pivoting is fine; adding columns to, or sorting, the DataFrames you were given changes the caller's data.")
def no_mutation(s):
    s.expect_no_mutation("base_returns", positions_of("C022"), PRICES.copy(), FX.copy(), "USD")
