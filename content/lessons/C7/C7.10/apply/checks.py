import math

import numpy as np
import pandas as pd
from scipy.stats import norm

from qcheck import check, expect, short

CALM, WILD = pd.read_csv("calm_bull_market.csv"), pd.read_csv("high_volatility_market.csv")
FIELDS = {"std_share_daily": "number", "std_share_weekly": "number", "std_share_monthly": "number", "calm_realised": "number",
          "wild_realised": "number", "calm_error_share": "number", "wild_error_share": "number",
          "seller_gains_when": ("realised below implied", "realised above implied")}
TRUE_SHARE = {1: 0.0482, 5: 0.1050, 21: 0.2131}   # mean over 60 seeds of 2,000 paths; the player is within sampling error


def bs(kind, S, K, T, r, v):
    F = S * math.exp(r * T)
    sd = v * math.sqrt(T)
    d1 = math.log(F / K) / sd + sd / 2
    c = math.exp(-r * T) * (F * norm.cdf(d1) - K * norm.cdf(d1 - sd))
    return (c, norm.cdf(d1)) if kind == "call" else (c - math.exp(-r * T) * (F - K), norm.cdf(d1) - 1)


def ref_error(times, path, kind, K, r, v, every=1):
    T = times[-1]
    premium, shares = bs(kind, path[0], K, T, r, v)
    account = premium - shares * path[0]
    for i in range(1, len(times)):
        account *= math.exp(r * (times[i] - times[i - 1]))
        if i < len(times) - 1 and i % every == 0:
            target = bs(kind, path[i], K, T - times[i], r, v)[1]
            account -= (target - shares) * path[i]
            shares = target
    return account + shares * path[-1] - (max(path[-1] - K, 0) if kind == "call" else max(K - path[-1], 0))


def env(market):
    rows = market[(market.date >= "2023-11-01") & (market.date <= "2024-10-31")]
    t = np.array([(pd.Timestamp(d) - pd.Timestamp("2023-11-01")).days for d in rows.date]) / 365
    return t, rows["index"].to_numpy(float)


@check("The error table on given paths", concept="deriv.delta_hedging",
       feedback="For each frequency, hedge every path with delta_hedge_error(..., every=frequency); mean and std (ddof=1) of "
       "the errors; std_share divides by the Black-Scholes premium at the paths' first price.")
def table(s):
    rng = np.random.default_rng(20261280)
    p = 100 * np.exp(np.hstack([np.zeros((40, 1)), np.cumsum(rng.normal(0, 0.015, (40, 30)), axis=1)]))
    t = np.linspace(0, 0.5, 31)
    got = s.call("error_table", t, p, "put", 98.0, 0.03, 0.22, [1, 3, 10])
    expect.true(isinstance(got, pd.DataFrame) and all(c in got.columns for c in ("mean", "std", "std_share")),
                f"`error_table(...)` should return a DataFrame with mean, std and std_share; it returned {short(got)}.")
    expect.equal([int(i) for i in got.index], [1, 3, 10], what="list(error_table(...).index)")
    premium = bs("put", 100.0, 98.0, 0.5, 0.03, 0.22)[0]
    for k in (1, 3, 10):
        e = np.array([ref_error(t, row, "put", 98.0, 0.03, 0.22, k) for row in p])
        expect.close(got.loc[k, "mean"], e.mean(), tol=1e-9, what=f"error_table(...).loc[{k}, 'mean']")
        expect.close(got.loc[k, "std"], e.std(ddof=1), tol=1e-9, what=f"error_table(...).loc[{k}, 'std']")
        expect.close(got.loc[k, "std_share"], e.std(ddof=1) / premium, tol=1e-9, what=f"error_table(...).loc[{k}, 'std_share']")


@check("An environment's first year as a path", concept="deriv.delta_hedging",
       feedback="Keep the rows from start to end inclusive; times are calendar days from start over 365, so the first is 0 "
       "and a weekend is 3/365; levels are the index column.")
def path(s):
    got = s.call("environment_path", WILD, "2023-11-01", "2024-10-31")
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`environment_path(...)` should return (times, levels); it returned {short(got)}.")
    t, lv = env(WILD)
    expect.seq_close(list(np.asarray(got[0], float)), list(t), tol=1e-12, what="environment_path(...)[0]")
    expect.seq_close(list(np.asarray(got[1], float)), list(lv), tol=1e-9, what="environment_path(...)[1]")


@check("FINDINGS: the spread of the error by frequency", category="numerical", concept="prob.monte_carlo_error",
       feedback="Each std_share comes from 2,000 simulated paths, so it carries a sampling error of a few per cent of itself; "
       "yours should lie close to about 4.8%, 10.5% and 21.3%. A much larger daily figure suggests the hedge is not rebalanced "
       "every row, or the delta uses the wrong time to expiry.")
def spread(s):
    found = s.findings(FIELDS)
    for name, k in (("daily", 1), ("weekly", 5), ("monthly", 21)):
        expect.close(found[f"std_share_{name}"], TRUE_SHARE[k], rel=0.12, what=f'FINDINGS["std_share_{name}"]')


@check("FINDINGS: the two histories", concept="deriv.hedge_cost",
       feedback="Realised volatility over all the window's log returns; the sold put struck at 90% of the first level, priced "
       "and hedged daily at 0.2190 with rate 0.043636; its error over its premium. The seller gains when the market moves "
       "less than the price assumed.")
def histories(s):
    found = s.findings(FIELDS)
    for label, market in (("calm", CALM), ("wild", WILD)):
        t, lv = env(market)
        expect.close(found[f"{label}_realised"], float(np.diff(np.log(lv)).std(ddof=1) * math.sqrt(252)), kind="numerical",
                     what=f'FINDINGS["{label}_realised"]')
        K = 0.9 * lv[0]
        share = ref_error(t, lv, "put", K, 0.043636, 0.2190) / bs("put", lv[0], K, t[-1], 0.043636, 0.2190)[0]
        expect.close(found[f"{label}_error_share"], share, tol=1e-7, what=f'FINDINGS["{label}_error_share"]')
    expect.equal(found["seller_gains_when"], "realised below implied", what='FINDINGS["seller_gains_when"]')


@check("Hidden check", hidden=True, category="correctness", concept="se.reproducibility",
       feedback="A hidden check reruns your simulate_paths and error_table with the seed the brief names. Your reported "
       "spreads must be exactly what they return: every simulated figure comes from that one generator.")
def reproduces(s):
    found = s.findings(FIELDS)
    p = s.call("simulate_paths", 1139.57, 364 / 365, 0.06, 0.2659, 252, 2000, np.random.default_rng(20261201))
    got = s.call("error_table", np.linspace(0, 364 / 365, 253), np.asarray(p), "call", 1140.0, 0.033952, 0.2659, [1, 5, 21])
    for name, k in (("daily", 1), ("weekly", 5), ("monthly", 21)):
        expect.close(found[f"std_share_{name}"], got.loc[k, "std_share"], tol=1e-12, what=f'FINDINGS["std_share_{name}"] against a rerun')


@check("The table keeps the frequencies in the order given", category="edge", concept="deriv.delta_hedging",
       feedback="Index the table by the frequencies exactly as given, one row each, even when they are not sorted.")
def order(s):
    rng = np.random.default_rng(20261281)
    p = 100 * np.exp(np.hstack([np.zeros((10, 1)), np.cumsum(rng.normal(0, 0.015, (10, 20)), axis=1)]))
    got = s.call("error_table", np.linspace(0, 0.4, 21), p, "call", 100.0, 0.03, 0.22, [7, 1, 3])
    expect.equal([int(i) for i in got.index], [7, 1, 3], what="list(error_table(..., [7, 1, 3]).index)")


@check("The spread grows as rebalancing thins", category="numerical", concept="deriv.delta_hedging",
       feedback="Daily, weekly and monthly spreads should grow roughly with the square root of the interval: about 2 and 4.5 "
       "times the daily figure. Equal spreads mean the frequency is not being used.")
def grows(s):
    found = s.findings(FIELDS)
    d, w, m = (float(found[f"std_share_{k}"]) for k in ("daily", "weekly", "monthly"))
    expect.true(d < w < m and 1.6 < w / d < 2.9 and 3.3 < m / d < 5.8, f"Spreads of {d:.4f}, {w:.4f} and {m:.4f} do not grow as rebalancing thins.")
