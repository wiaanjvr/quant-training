import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

R = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().iloc[1:]
KEYS = ("forecasts", "days", "exceedances", "kupiec_p", "independence_p", "coverage_p", "mean_exceedance_loss")
FIELDS = {"historical_exceedances": "number", "historical_kupiec_p": "number", "historical_independence_p": "number",
          "ewma_exceedances": "number", "ewma_kupiec_p": "number", "ewma_independence_p": "number",
          "preferred": ("historical", "ewma", "neither")}


def environment(name):
    m = pd.read_csv(f"{name}_market.csv", parse_dates=["date"]).set_index("date")["index"]
    return m.pct_change().iloc[1:]


def xlogy(k, p):
    return k * math.log(p) if k else 0.0


def reference(returns, model, c, window=250):
    """Loops written out: the EWMA recursion by hand; the transitions counted pair by pair."""
    x = list(returns.to_numpy(dtype=float))
    if model == "historical":
        var = [-float(np.quantile(x[t - window:t], 1 - c)) for t in range(window, len(x))]
    else:
        v, sig = None, []
        for r in x:
            v = r * r if v is None else 0.94 * v + 0.06 * r * r
            sig.append(math.sqrt(v))
        var = [stats.norm.ppf(c) * sig[t - 1] for t in range(window, len(x))]
    out = x[window:]
    flags = [r < -q for r, q in zip(out, var)]
    n, k, p = len(flags), sum(flags), 1 - c
    ph = k / n
    pof = -2 * (xlogy(n - k, 1 - p) + xlogy(k, p) - xlogy(n - k, 1 - ph) - xlogy(k, ph))
    t = list(zip(flags[:-1], flags[1:]))
    c00, c01 = t.count((False, False)), t.count((False, True))
    c10, c11 = t.count((True, False)), t.count((True, True))
    pi = (c01 + c11) / len(t)
    p01 = c01 / (c00 + c01) if c00 + c01 else 0.0
    p11 = c11 / (c10 + c11) if c10 + c11 else 0.0
    ind = -2 * (xlogy(c00 + c10, 1 - pi) + xlogy(c01 + c11, pi) - xlogy(c00, 1 - p01) - xlogy(c01, p01)
                - xlogy(c10, 1 - p11) - xlogy(c11, p11))
    losses = [-r for r, f in zip(out, flags) if f]
    return {"forecasts": var, "days": n, "exceedances": k, "kupiec_p": stats.chi2.sf(pof, 1),
            "independence_p": stats.chi2.sf(ind, 1), "coverage_p": stats.chi2.sf(pof + ind, 2),
            "mean_exceedance_loss": float(np.mean(losses)) if losses else 0.0}


def agrees(s, returns, model, c, window, label):
    got = s.call("backtest_var", returns, model, c, window)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`backtest_var({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    ref = reference(returns, model, c, window)
    f = got["forecasts"]
    expect.true(isinstance(f, pd.Series) and len(f) == ref["days"] and f.index.equals(returns.index[window:]),
                f"`backtest_var({label})['forecasts']` should be a Series of {ref['days']} forecasts dated from "
                f"{returns.index[window].date()} (the day each applies to); it is {short(f)}.")
    a, e = f.to_numpy(dtype=float), np.array(ref["forecasts"])
    worst = int(np.argmax(np.abs(a - e)))
    expect.close(a[worst], e[worst], rel=1e-9, what=f"backtest_var({label})['forecasts'] on {returns.index[window + worst].date()}")
    for key in ("days", "exceedances"):
        expect.equal(int(got[key]), ref[key], what=f"backtest_var({label})['{key}']")
    for key in ("kupiec_p", "independence_p", "coverage_p", "mean_exceedance_loss"):
        expect.close(float(got[key]), float(ref[key]), rel=1e-9, tol=1e-12, what=f"backtest_var({label})['{key}']")


@check("Both models on the index at 95%", concept="risk.var_backtesting",
       feedback="Each forecast uses only the returns before its day: the previous 250 for the historical model (its quantile "
       "by np.quantile's default linear interpolation), the EWMA variance known at the previous close for the other. An "
       "exceedance is a return below minus that day's forecast.")
def index(s):
    for model in ("historical", "ewma"):
        agrees(s, R, model, 0.95, 250, f"returns, '{model}', 0.95")


@check("Another window and another confidence", category="edge", concept="risk.historical_var",
       feedback="The window and the confidence are parameters: the first forecast falls on the window + 1-th return, and the "
       "quantile is taken at 1 - confidence.")
def parameters(s):
    agrees(s, R, "historical", 0.99, 500, "returns, 'historical', 0.99, 500")


@check("A history with no exceedances", category="edge", concept="stat.p_values",
       feedback="When nothing exceeds, Kupiec's statistic uses 0 log 0 = 0, the independence statistic is 0 (p-value 1), and "
       "the mean exceedance loss is 0.0, not NaN.")
def none(s):
    calm = pd.Series(np.tile([0.001, -0.001, 0.0005, -0.0005], 100), index=pd.bdate_range("2020-01-01", periods=400))
    agrees(s, calm, "historical", 0.95, 250, "a history with no exceedances, 'historical', 0.95")


@check("FINDINGS and the review", concept="risk.expected_shortfall",
       feedback="FINDINGS must carry your function's figures for the index at 95% with a 250-day window; the preferred model "
       "is the one with both p-values at or above 0.05. report.md states each model's exceedances and independence p-value.")
def findings(s):
    found = s.findings(FIELDS)
    for model in ("historical", "ewma"):
        ref = reference(R, model, 0.95)
        expect.equal(int(found[f"{model}_exceedances"]), ref["exceedances"], what=f'FINDINGS["{model}_exceedances"]')
        expect.close(found[f"{model}_kupiec_p"], ref["kupiec_p"], rel=1e-9, what=f'FINDINGS["{model}_kupiec_p"]')
        expect.close(found[f"{model}_independence_p"], ref["independence_p"], rel=1e-9,
                     what=f'FINDINGS["{model}_independence_p"]')
    expect.true(found["preferred"] == "ewma", 'FINDINGS["preferred"]: which model has both p-values at or above 0.05?')
    s.report(["Method", "Results", "Limitations"], min_words=15)
    s.expect_figures_reported({"the historical model's exceedances": found["historical_exceedances"],
                               "the EWMA model's exceedances": found["ewma_exceedances"],
                               "the historical independence p-value": found["historical_independence_p"],
                               "the EWMA independence p-value": found["ewma_independence_p"]}, rel=0.005)


@check("The returns are left as they were", category="quality", concept="risk.var_backtesting",
       feedback="Squaring, shifting or filling the Series you were given changes the caller's data: work on new objects.")
def no_mutation(s):
    s.expect_no_mutation("backtest_var", R.copy(), "ewma", 0.99)


@check("Hidden check", hidden=True, concept="risk.var_backtesting",
       feedback="A hidden history the firm never lived through, in which a sell-off came with collapsing liquidity: your "
       "historical-model figures differ from the reference. Check that each day's window ends the day before, and that the "
       "independence test counts consecutive pairs over all forecast days.")
def liquidity(s):
    agrees(s, environment("liquidity_crisis"), "historical", 0.95, 250, "a hidden history")


@check("Hidden check", hidden=True, category="numerical", concept="prob.fat_tails",
       feedback="A hidden history with a sharp rise in interest rates, at 99% with the EWMA model: your figures differ from "
       "the reference. Check that the EWMA is seeded with the series' first return and that the forecast for a day uses "
       "the variance known at the previous close.")
def rate_shock(s):
    agrees(s, environment("rate_shock"), "ewma", 0.99, 250, "a hidden history")
