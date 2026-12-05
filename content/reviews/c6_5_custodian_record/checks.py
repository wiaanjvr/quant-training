import math

import numpy as np
from scipy import stats

from qcheck import check, expect, short


def record(seed, n=250, vol=0.004, scale=1.0):
    rng = np.random.default_rng(seed)
    sigma = vol * np.exp(0.6 * np.sin(np.arange(n) / 25))
    returns = rng.standard_t(4, n) / math.sqrt(2) * sigma
    forecasts = stats.norm.ppf(0.99) * vol * scale * np.ones(n)
    return [float(r) for r in returns], [float(f) for f in forecasts]


def reference(returns, forecasts, c):
    x = sum(1 for r, v in zip(returns, forecasts) if r < -v)
    n, p = len(returns), 1 - c
    binom = sum(math.comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(x, n + 1))
    ph = x / n
    lr = -2 * ((n - x) * math.log(1 - p) + (x * math.log(p) if x else 0) - ((n - x) * math.log(1 - ph) if x < n else 0)
               - (x * math.log(ph) if x else 0))
    losses = [-r for r, v in zip(returns, forecasts) if r < -v]
    return {"exceedances": x, "binomial_p": binom, "kupiec_p": stats.chi2.sf(lr, 1),
            "mean_exceedance_loss": float(np.mean(losses)) if losses else 0.0}


def compare(s, returns, forecasts, label):
    got = s.call("review", returns, forecasts, 0.99)
    keys = {"exceedances", "binomial_p", "kupiec_p", "mean_exceedance_loss"}
    expect.true(isinstance(got, dict) and keys <= set(got), f"`review({label})` should return a dict with {sorted(keys)}; it "
                f"returned {short(got)}.")
    ref = reference(returns, forecasts, 0.99)
    expect.equal(int(got["exceedances"]), ref["exceedances"], what=f"review({label})['exceedances']")
    for key in ("binomial_p", "kupiec_p", "mean_exceedance_loss"):
        expect.close(float(got[key]), float(ref[key]), rel=1e-9, tol=1e-12, what=f"review({label})['{key}']")


@check("The custodian's year", concept="risk.var_backtesting",
       feedback="Count days with a return strictly below minus that day's forecast; P(X >= x) under Binomial(n, 1 - "
       "confidence) includes x itself; Kupiec's statistic is compared with a chi-square on one degree of freedom.")
def year(s):
    compare(s, *record(20261231), "the custodian's 250 days")


@check("The average loss beyond the VaR", concept="risk.expected_shortfall",
       feedback="Average the losses (as positive numbers) over the exceedance days only.")
def depth(s):
    compare(s, *record(20270101, n=400, scale=0.9), "another fund's 400 days")


@check("A year without exceedances; a return exactly at the VaR", category="edge", concept="risk.var_backtesting",
       feedback="With no exceedances Kupiec's statistic uses 0 log 0 = 0 and the mean loss is 0.0. A return exactly equal to "
       "minus the forecast is not an exceedance.")
def edges(s):
    returns, forecasts = record(20270102, scale=3.0)
    returns[10] = -forecasts[10]
    compare(s, returns, forecasts, "a calm year with one return exactly at the VaR")
