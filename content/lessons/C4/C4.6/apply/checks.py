import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
YIELDS = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"]
COLS = ["annual_return", "volatility", "sharpe", "sharpe_low", "sharpe_high", "sortino", "beta", "treynor",
        "tracking_error", "information_ratio", "tracking_difference", "max_drawdown"]
# Long-run 95% circular block-bootstrap intervals (21-day blocks, 100,000 resamples): gen_c46.py.
LONG_RUN = {"wexcombe": (-0.9225, 1.4177), "linden": (-0.9579, 1.3854)}


def reference(nav):
    """Plain arrays and loops; the running peak by hand."""
    out = {}
    dates = list(nav.index)
    level = INDEX.reindex(nav.index).to_numpy()
    b = level[1:] / level[:-1] - 1
    rf = np.array([YIELDS[d] / 252 for d in dates[1:]])
    me = b - rf
    for m in nav.columns:
        p = nav[m].to_numpy()
        r = p[1:] / p[:-1] - 1
        e, a = r - rf, r - b
        n = len(r)
        sd_e = e.std(ddof=1)
        s_d = e.mean() / sd_e
        se = math.sqrt(252 * (1 + s_d**2 / 2) / n)
        beta = ((e - e.mean()) * (me - me.mean())).sum() / ((me - me.mean()) ** 2).sum()
        peak, worst = p[0], 0.0
        for v in p:
            peak = max(peak, v)
            worst = min(worst, v / peak - 1)
        out[m] = {"annual_return": np.prod(1 + r) ** (252 / n) - 1, "volatility": r.std(ddof=1) * math.sqrt(252),
                  "sharpe": s_d * math.sqrt(252), "sharpe_low": s_d * math.sqrt(252) - 1.96 * se,
                  "sharpe_high": s_d * math.sqrt(252) + 1.96 * se,
                  "sortino": e.mean() / math.sqrt(np.mean(np.minimum(e, 0) ** 2)) * math.sqrt(252),
                  "beta": beta, "treynor": e.mean() * 252 / beta, "tracking_error": a.std(ddof=1) * math.sqrt(252),
                  "information_ratio": a.mean() / a.std(ddof=1) * math.sqrt(252),
                  "tracking_difference": np.prod(1 + r) - np.prod(1 + b), "max_drawdown": worst}
    return out


REF = reference(NAV)


def card(s, nav, label):
    got = s.call("scorecard", nav, INDEX, YIELDS)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(nav.columns) and set(COLS) <= set(got.columns),
                f"`scorecard({label}, index, yields)` should be a DataFrame indexed by manager with the columns {COLS}; it "
                f"returned {short(got)}.")
    return got


def agrees(got, ref, columns, label):
    for m, row in ref.items():
        for col in columns:
            expect.close(float(got.loc[m, col]), float(row[col]), rel=1e-9, tol=1e-12, what=f"scorecard({label}).loc['{m}', '{col}']")


@check("Returns, volatility and the Sharpe ratio with Lo's interval", concept="port.sharpe",
       feedback="Annual return compounds the daily returns: (1 + R)^(252 / n) - 1. The Sharpe ratio uses excess returns "
       "(the same date's yield over 252); its interval is plus and minus 1.96 of Lo's standard error.")
def sharpe(s):
    agrees(card(s, NAV, "nav"), REF, ["annual_return", "volatility", "sharpe", "sharpe_low", "sharpe_high"], "nav")


@check("Sortino, beta and Treynor", concept="port.treynor",
       feedback="Sortino divides by the downside deviation over every day. Beta is the OLS slope of the manager's excess "
       "returns on the benchmark's excess returns; Treynor is the annual mean excess return over beta.")
def market(s):
    agrees(card(s, NAV, "nav"), REF, ["sortino", "beta", "treynor"], "nav")


@check("Tracking error, information ratio and tracking difference", concept="port.information_ratio",
       feedback="The active return is the daily difference from the benchmark: its sample standard deviation times "
       "sqrt(252) is the tracking error, its mean over that standard deviation times sqrt(252) the information ratio. "
       "The tracking difference compares the two compound returns over the whole period.")
def active(s):
    agrees(card(s, NAV, "nav"), REF, ["tracking_error", "information_ratio", "tracking_difference"], "nav")


@check("Maximum drawdown from the NAV", concept="fin.drawdown",
       feedback="Track the running peak of the NAV; the drawdown on a day is NAV / peak - 1; report the most negative.")
def drawdown(s):
    agrees(card(s, NAV, "nav"), REF, ["max_drawdown"], "nav")


@check("A single manager, over a shorter period", category="edge", concept="port.sharpe",
       feedback="Nothing in the scorecard is specific to two managers or to three years: every figure uses the returns "
       "from the second date of whatever NAVs it is given.")
def single(s):
    part = NAV.loc["2025-01-02":, ["linden"]]
    agrees(card(s, part, "linden_since_2025"), reference(part), COLS, "linden_since_2025")


@check("The bootstrap draws only from rng, reproducibly", concept="stat.bootstrap_ci",
       feedback="Take every random number from the rng argument (rng.integers), never from np.random's global functions: "
       "the same seed must give the same interval, another seed a different one.")
def reproducible(s):
    e = NAV["linden"].pct_change().iloc[1:] - YIELDS.reindex(NAV.index[1:]) / 252
    got = s.expect_reproducible("bootstrap_sharpe_interval", e, n_boot=300)
    expect.true(isinstance(got, tuple) and len(got) == 2, f"`bootstrap_sharpe_interval` should return a tuple (low, high); it returned {short(got)}.")
    expect.true(not s.uses_global_random(within="bootstrap_sharpe_interval"),
                "`bootstrap_sharpe_interval` uses np.random's global functions; draw from rng instead.")


@check("The bootstrap interval is where a circular block bootstrap puts it", category="numerical", concept="stat.bootstrap_ci",
       feedback="Resample whole 21-day blocks, wrapping round the end, to the original length; compute each resample's "
       "annual Sharpe ratio; take the 2.5% and 97.5% quantiles. Resampling single days, or forgetting to annualise, moves "
       "the interval.")
def bootstrap(s):
    for m, (lo, hi) in LONG_RUN.items():
        e = NAV[m].pct_change().iloc[1:] - YIELDS.reindex(NAV.index[1:]) / 252
        got = s.call("bootstrap_sharpe_interval", e, np.random.default_rng(20270112), n_boot=2000, block=21)
        se = math.sqrt(0.025 * 0.975 / 2000) / 0.085                  # quantile standard error at this sample size
        expect.estimate(got[0], lo, se, what=f"bootstrap_sharpe_interval({m}_excess, rng, 2000, 21)[0]")
        expect.estimate(got[1], hi, se, what=f"bootstrap_sharpe_interval({m}_excess, rng, 2000, 21)[1]")


@check("Nothing passed in is changed", category="quality", concept="port.sharpe",
       feedback="Compute returns and drawdowns into new objects; never add columns to the NAV table.")
def no_mutation(s):
    s.expect_no_mutation("scorecard", NAV.copy(), INDEX.copy(), YIELDS.copy())
