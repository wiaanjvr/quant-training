import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
RF = _c[(_c["currency"] == "USD") & (_c["tenor"] == "3M")].set_index("date")["yield"] / 252
INDEX = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna()
FUNDS = NAV.pct_change().iloc[1:]
_months = set(pd.Series(NAV.index, index=NAV.index).groupby([NAV.index.year, NAV.index.month]).max())
FLAG_W = {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}


def flagship():
    """Money per fund, drifting daily, reset to target at month ends."""
    money, out = dict(FLAG_W), []
    for d in FUNDS.index:
        before = sum(money.values())
        money = {f: m * (1 + FUNDS.at[d, f]) for f, m in money.items()}
        after = sum(money.values())
        out.append(after / before - 1)
        if d in _months:
            money = {f: after * w for f, w in FLAG_W.items()}
    return pd.Series(out, index=FUNDS.index)


MODEL = flagship()


def pairs(a, b):
    common = [d for d in a.index if d in b.index and not (math.isnan(a[d]) or math.isnan(b[d]))]
    return [a[d] - b[d] for d in common]


def mean(x):
    return sum(x) / len(x)


def sd(x):
    m = mean(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))


E = pairs(MODEL, RF)
A = pairs(MODEL, INDEX)
SHARPE = mean(E) / sd(E) * math.sqrt(252)
SORTINO = mean(E) / math.sqrt(sum(min(v, 0.0) ** 2 for v in E) / len(E)) * math.sqrt(252)
TE = sd(A) * math.sqrt(252)
IR = mean(A) / sd(A) * math.sqrt(252)
# Mean and spread of the reference interval's ends over 200 seeds (blocks of 21, 2,000 resamples, level 0.90).
INTERVAL = ((-0.84525, 0.02623), (0.95444, 0.02678))


def drawdown(returns):
    level, peak, worst = 1.0, 1.0, 0.0
    for r in returns:
        level *= 1 + r
        peak = max(peak, level)
        worst = min(worst, level / peak - 1)
    return worst


@check("Covariance and portfolio volatility", concept="port.portfolio_variance",
       feedback="The sample covariance (ddof=1) of daily returns times 252; the volatility is the square root of w' Sigma "
       "w with the weights matched to the matrix by label, whatever order they arrive in.")
def risk(s):
    cov = s.call("annualised_covariance", FUNDS[["MWEI", "SGBE", "KGLD", "HAEF"]])
    expect.true(isinstance(cov, pd.DataFrame), f"`annualised_covariance(...)` should return a DataFrame, but it returned {short(cov)}.")
    ref = np.cov(FUNDS[["MWEI", "SGBE", "KGLD", "HAEF"]].to_numpy().T, ddof=1) * 252
    expect.close(cov.loc["MWEI", "SGBE"], ref[0, 1], kind="closed_form", what='annualised_covariance(...).loc["MWEI", "SGBE"]')
    weights = pd.Series({"KGLD": 0.10, "HAEF": 0.15, "MWEI": 0.40, "SGBE": 0.35})
    w = np.array([0.40, 0.35, 0.10, 0.15])
    expect.close(s.call("portfolio_volatility", weights, pd.DataFrame(ref, index=cov.index, columns=cov.columns)),
                 math.sqrt(w @ ref @ w), kind="closed_form", what="portfolio_volatility(weights in another order, cov)")


@check("Sharpe and Sortino, as the sheet defines them", concept="port.sortino",
       feedback="Excess returns on the dates both series have. Sharpe divides by the sample standard deviation; Sortino by "
       "the root mean square of the negative excess returns over all days, with no ddof.")
def ratios(s):
    expect.close(s.call("sharpe", MODEL, RF), SHARPE, kind="numerical", what="sharpe(flagship, rf)")
    expect.close(s.call("sortino", MODEL, RF), SORTINO, kind="numerical", what="sortino(flagship, rf)")


@check("Tracking error and the information ratio", concept="port.information_ratio",
       feedback="Daily active returns on the common dates: TE is their sample standard deviation times sqrt(252), and IR "
       "their mean over that standard deviation, times sqrt(252).")
def active(s):
    expect.close(s.call("tracking_error", MODEL, INDEX), TE, kind="numerical", what="tracking_error(flagship, index)")
    expect.close(s.call("information_ratio", MODEL, INDEX), IR, kind="numerical", what="information_ratio(flagship, index)")


@check("Maximum drawdown", concept="fin.drawdown",
       feedback="The growth of 1, its running peak from the starting 1, and the most negative value over peak minus one.")
def mdd(s):
    expect.close(s.call("max_drawdown", MODEL), drawdown(MODEL), kind="closed_form", what="max_drawdown(flagship)")


@check("The Sharpe ratio's interval", category="numerical", concept="stat.bootstrap_ci",
       feedback="Circular blocks of 21 days, 2,000 resamples, the 5th and 95th percentiles of the resampled Sharpe ratios. "
       "Each resample is n days of excess returns: ceil(n / block) blocks, each starting at a uniform day and wrapping round.")
def interval(s):
    got = s.call("sharpe_interval", MODEL, RF, 21, 2000, 0.90, rng=np.random.default_rng(20261260))
    expect.true(isinstance(got, (tuple, list)) and len(got) == 2, f"`sharpe_interval(...)` should return (low, high), but it returned {short(got)}.")
    expect.estimate(got[0], INTERVAL[0][0], INTERVAL[0][1] * 1.05, what="sharpe_interval(...)[0]")
    expect.estimate(got[1], INTERVAL[1][0], INTERVAL[1][1] * 1.05, what="sharpe_interval(...)[1]")


@check("Reproducible, from the rng it is given", category="quality", concept="stat.bootstrap_ci",
       feedback="Draw every random number from the `rng` argument: the same seed must give the same interval, and no draw "
       "may come from numpy's or Python's global random state.")
def reproducible(s):
    s.expect_reproducible("sharpe_interval", MODEL.iloc[:300], RF, 10, 300, 0.80)
    expect.true(not s.uses_global_random(within="sharpe_interval"), "`sharpe_interval` draws from global random state.")


@check("Nothing passed in is changed", category="quality", concept="port.sharpe",
       feedback="Align into new objects; never fill or drop rows of the caller's Series.")
def no_mutation(s):
    s.expect_no_mutation("sharpe", MODEL.copy(), RF.copy())
    s.expect_no_mutation("sharpe_interval", MODEL.iloc[:200].copy(), RF.copy(), 10, 100, 0.9, np.random.default_rng(1))


@check("Hidden check", hidden=True, category="edge", concept="port.sharpe",
       feedback="A hidden check passes returns and a risk-free rate whose dates do not line up, with gaps. Every ratio uses "
       "only the dates both series have.")
def misaligned(s):
    r = MODEL.iloc[30:].copy()
    r.iloc[[5, 6, 7]] = np.nan
    rf = RF.drop(RF.index[[100, 101]])
    e = pairs(r, rf)
    expect.close(s.call("sharpe", r, rf), mean(e) / sd(e) * math.sqrt(252), kind="numerical", what="sharpe on misaligned series")
    expect.close(s.call("sortino", r, rf), mean(e) / math.sqrt(sum(min(v, 0.0) ** 2 for v in e) / len(e)) * math.sqrt(252),
                 kind="numerical", what="sortino on misaligned series")


@check("Hidden check", hidden=True, category="edge", concept="fin.drawdown",
       feedback="A hidden check passes a record that falls from its first day, and one that never falls. The running peak "
       "starts at the 1 invested before the first return, and a record that never falls has a drawdown of 0.0.")
def drawdown_edges(s):
    falling = pd.Series([-0.02, -0.01, 0.015, -0.005])
    expect.close(s.call("max_drawdown", falling), drawdown(falling), kind="closed_form", what="max_drawdown of a falling start")
    expect.close(s.call("max_drawdown", pd.Series([0.01, 0.02, 0.0])), 0.0, tol=1e-15, what="max_drawdown of a record that never falls")


@check("Hidden check", hidden=True, category="numerical", concept="stat.bootstrap_ci",
       feedback="A hidden check asks for a narrower level. A percentile interval at level L takes the (1 - L)/2 and "
       "(1 + L)/2 quantiles of the resampled ratios; a 50% interval must sit inside a 90% one from the same draws.")
def levels(s):
    wide = s.call("sharpe_interval", MODEL, RF, 21, 1000, 0.90, rng=np.random.default_rng(20261261))
    narrow = s.call("sharpe_interval", MODEL, RF, 21, 1000, 0.50, rng=np.random.default_rng(20261261))
    expect.true(wide[0] < narrow[0] < SHARPE + 0.5 and SHARPE - 0.5 < narrow[1] < wide[1], "levels")
