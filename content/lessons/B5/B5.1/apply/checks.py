import math

import numpy as np
import pandas as pd
from scipy import optimize, stats

from qcheck import check, expect, short

RETURNS = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change().dropna().to_numpy()
_closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
SHARES = _closes.pct_change().dropna()
HIGH_VOL = pd.read_csv("high_volatility_market.csv", parse_dates=["date"]).set_index("date")["index"].pct_change().dropna()
KEYS = {"loglik_normal", "loglik_t", "df", "loc", "scale", "df_se", "lr", "aic_normal", "aic_t", "bic_normal", "bic_t",
        "q001_normal", "q001_t"}
FIELDS = {"lr": "number", "bic_gap": "number", "df": "number", "df_se": "number", "q001_normal": "number",
          "q001_t": "number", "q001_data": "number", "shares_preferring_t": "number", "prefer_t": "bool",
          "explanation": "text"}
# Every one of the 60 shares has a lower BIC under the t: content/datasets/generators/lesson_files/b5a/b5_1_figures.py
SHARES_PREFERRING_T = 60


def t_max(x):
    """Reference maximum: Nelder-Mead over (loc, log scale, log df), df bounded to [1, 1000], from scipy's own fit."""
    d0, l0, s0 = stats.t.fit(x)
    f = lambda p: -stats.t.logpdf(x, math.exp(p[2]), p[0], math.exp(p[1])).sum()
    res = optimize.minimize(f, [l0, math.log(s0), math.log(min(max(d0, 1.0001), 999.0))], method="Nelder-Mead",
                            bounds=[(None, None), (None, None), (0.0, math.log(1000.0))],
                            options={"xatol": 1e-11, "fatol": 1e-11, "maxiter": 40000})
    return np.array([math.exp(res.x[2]), res.x[0], math.exp(res.x[1])]), -res.fun


def t_se(x, theta, rel=3e-4):
    """Standard errors from a central-difference Hessian (second differences on the diagonal)."""
    f = lambda p: -stats.t.logpdf(x, p[0], p[1], p[2]).sum()
    h = rel * np.abs(theta)
    H = np.empty((3, 3))
    f0 = f(theta)
    for i in range(3):
        e = np.zeros(3)
        e[i] = h[i]
        H[i, i] = (f(theta + e) - 2 * f0 + f(theta - e)) / h[i] ** 2
        for j in range(i + 1, 3):
            d = np.zeros(3)
            d[j] = h[j]
            H[i, j] = H[j, i] = (f(theta + e + d) - f(theta + e - d) - f(theta - e + d) + f(theta - e - d)) / (4 * h[i] * h[j])
    return np.sqrt(np.diag(np.linalg.inv(H)))


def reference(returns):
    x = np.asarray(returns, dtype=float)
    n = len(x)
    mu, sigma = stats.norm.fit(x)
    lln = float(stats.norm.logpdf(x, mu, sigma).sum())
    theta, llt = t_max(x)
    return {"loglik_normal": lln, "loglik_t": llt, "df": theta[0], "loc": theta[1], "scale": theta[2],
            "se": t_se(x, theta) if 1 < theta[0] < 1000 else None, "lr": 2 * (llt - lln), "n": n,
            "q001_normal": float(stats.norm.ppf(0.001, mu, sigma))}


def compared(s, data, label):
    got = s.call("compare_models", data)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`compare_models({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    for key in KEYS:
        expect.true(np.isfinite(float(got[key])), f'`compare_models({label})["{key}"]` is {short(got[key])}, not a number.')
    return got


def agree(s, data, label, se_check=True):
    got = compared(s, data, label)
    ref = reference(data)
    mine = np.array([float(got["df"]), float(got["loc"]), float(got["scale"])])
    expect.close(got["loglik_normal"], ref["loglik_normal"], kind="closed_form", what=f'compare_models({label})["loglik_normal"]')
    expect.close(got["loglik_t"], float(stats.t.logpdf(np.asarray(data, float), *mine).sum()), kind="closed_form",
                 what=f'compare_models({label})["loglik_t"], the log-likelihood at your own df, loc and scale')
    expect.close(got["loglik_t"], ref["loglik_t"], kind="numerical", what=f'compare_models({label})["loglik_t"]')
    if ref["se"] is None:
        expect.close(mine[0], ref["df"], tol=1e-4, what=f'compare_models({label})["df"]')
    else:
        for i, key in enumerate(("df", "loc", "scale")):
            want = [ref["df"], ref["loc"], ref["scale"]][i]
            expect.true(abs(mine[i] - want) <= 0.1 * ref["se"][i],
                        f'`compare_models({label})["{key}"]` gave {mine[i]:.6g}; the maximum is at {want:.6g}, more than a '
                        f"tenth of a standard error ({ref['se'][i]:.3g}) away. The optimiser stopped before the peak.")
        if se_check:
            expect.close(got["df_se"], ref["se"][0], rel=1e-2, what=f'compare_models({label})["df_se"]')
    expect.close(got["lr"], 2 * (float(got["loglik_t"]) - float(got["loglik_normal"])), kind="closed_form",
                 what=f'compare_models({label})["lr"]')
    n = ref["n"]
    for name, k in (("normal", 2), ("t", 3)):
        ll = float(got[f"loglik_{name}"])
        expect.close(got[f"aic_{name}"], 2 * k - 2 * ll, kind="closed_form", what=f'compare_models({label})["aic_{name}"]')
        expect.close(got[f"bic_{name}"], k * math.log(n) - 2 * ll, kind="closed_form", what=f'compare_models({label})["bic_{name}"]')
    expect.close(got["q001_normal"], ref["q001_normal"], kind="closed_form", what=f'compare_models({label})["q001_normal"]')
    expect.close(got["q001_t"], float(stats.t.ppf(0.001, *mine)), kind="closed_form",
                 what=f'compare_models({label})["q001_t"], the 0.1% quantile of your fitted t')
    return got


@check("The index: normal against t", concept="stat.model_comparison",
       feedback="Fit the normal in closed form (sigma dividing by n) and the t by maximising its log-likelihood with df in "
       "[1, 1000]; LR is twice the gain in log-likelihood; AIC is 2k - 2 log L and BIC k ln(n) - 2 log L, with k = 2 for "
       "the normal and 3 for the t; the quantiles are each fitted model's `ppf(0.001)`.")
def index(s):
    agree(s, RETURNS, "returns")


@check("The standard error of df comes from the whole observed information", concept="stat.fisher_information",
       feedback="Take the Hessian of the t's negative log-likelihood in (df, loc, scale) at the estimate, invert all of "
       "it, and take the square root of the df entry. One over the square root of the Hessian's df entry ignores the "
       "correlation between df and scale and comes out about a quarter too small.")
def df_se(s):
    got = compared(s, RETURNS, "returns")
    theta, _ = t_max(RETURNS)
    expect.close(got["df_se"], t_se(RETURNS, theta)[0], rel=1e-2, what='compare_models(returns)["df_se"]')


@check("A single share, BWS", concept="stat.mle",
       feedback="The same comparison on Brightwater Software's daily simple returns: a fatter-tailed, more volatile "
       "series than the index.")
def bws(s):
    agree(s, SHARES["BWS"].to_numpy(), "BWS's returns")


@check("Lists and Series are accepted and nothing is changed", category="quality", concept="stat.mle",
       feedback="Convert the input with `np.asarray(..., dtype=float)` into a new array before fitting; never sort or "
       "overwrite the caller's returns.")
def inputs(s):
    compared(s, list(RETURNS[:300]), "a list of 300 returns")
    compared(s, SHARES["ALD"], "a Series of ALD's returns")
    s.expect_no_mutation("compare_models", SHARES["ALD"].copy())


@check("FINDINGS: how much better, in Ingrid's terms", concept="stat.model_comparison",
       feedback="Each figure must reproduce from compare_models on the index's returns; q001_data is "
       "`np.quantile(returns, 0.001)`; the share count fits every one of the 60 shares in `prices.csv` on its own daily "
       "simple returns and counts the lower BICs under the t.")
def findings(s):
    found = s.findings(FIELDS)
    ref = reference(RETURNS)
    theta = np.array([ref["df"], ref["loc"], ref["scale"]])
    se = ref["se"]
    expect.close(found["lr"], ref["lr"], tol=0.01, what='FINDINGS["lr"]')
    expect.close(found["bic_gap"], ref["lr"] - math.log(ref["n"]), tol=0.01, what='FINDINGS["bic_gap"]')
    expect.true(abs(float(found["df"]) - theta[0]) <= 0.1 * se[0], f'FINDINGS["df"] gave {found["df"]}; the maximum is at {theta[0]:.4f}.')
    expect.close(found["df_se"], se[0], rel=1e-2, what='FINDINGS["df_se"]')
    expect.close(found["q001_normal"], ref["q001_normal"], kind="closed_form", what='FINDINGS["q001_normal"]')
    # the far quantile is sensitive to the fit: 0.5% allows a fit within about 0.0007 of the maximum log-likelihood
    expect.close(found["q001_t"], float(stats.t.ppf(0.001, *theta)), rel=5e-3, what='FINDINGS["q001_t"]')
    expect.close(found["q001_data"], float(np.quantile(RETURNS, 0.001)), kind="closed_form", what='FINDINGS["q001_data"]')
    expect.equal(int(found["shares_preferring_t"]), SHARES_PREFERRING_T, what='FINDINGS["shares_preferring_t"]')
    expect.true(bool(found["prefer_t"]), 'FINDINGS["prefer_t"]: a BIC lower by more than 100 and a likelihood ratio of 116 favour which model?')


@check("Hidden check", hidden=True, category="edge", concept="stat.mle",
       feedback="A hidden case passes returns in percent rather than decimals. Maximum likelihood does not care about "
       "units: df is unchanged, loc and scale scale up, and every log-likelihood shifts by the same amount, so LR is "
       "unchanged. A fit that starts from fixed numbers, or takes fixed-size steps, breaks when the units change.")
def percent(s):
    agree(s, 100 * RETURNS, "returns in percent")


@check("Hidden check", hidden=True, category="edge", concept="calc.constrained_solvers",
       feedback="A hidden case has tails so heavy that the unconstrained maximum has fewer than one degree of freedom. "
       "The brief bounds df to [1, 1000]: the fit must respect the bound, and the best fit then lies on it.")
def bound(s):
    heavy = 0.02 * np.random.default_rng(20261212).standard_t(0.75, 500)
    got = agree(s, heavy, "a very heavy-tailed sample", se_check=False)
    expect.close(got["df"], 1.0, tol=1e-4, what='compare_models(...)["df"]')


@check("Hidden check", hidden=True, category="correctness", concept="stat.model_comparison",
       feedback="A hidden case runs the comparison on a market history your code has not seen, a long high-volatility "
       "spell. The same method must reproduce the reference figures there.")
def unseen(s):
    agree(s, HIGH_VOL.to_numpy(), "an unseen market's returns")
