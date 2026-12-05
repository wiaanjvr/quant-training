import numpy as np
import pandas as pd
from scipy import stats

from qcheck import CheckFailed, check, expect, short

FACTORS = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
SIX = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
_fund = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
_strategies = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
BOOKS = pd.concat([_fund.rename("Wrenfield Smaller Companies Fund"), _strategies], axis=1).sub(FACTORS["RF"], axis=0)
ASSETS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")
MODELS = pd.read_csv("model_portfolios_daily.csv", parse_dates=["date"]).set_index("date")
FLAGSHIP = MODELS["flagship"] - ASSETS["RF"]
KEYS = {"alpha", "alpha_se", "alpha_t", "alpha_p", "betas", "beta_t", "r2", "residual_vol", "n"}


def reference(y, F, ppy, lags):
    """Normal equations; the long-run covariance of the scores summed pair by pair."""
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    yv = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(yv))] + [data[c].to_numpy(float) for c in data.columns])
    n, k = X.shape
    b = np.linalg.solve(X.T @ X, X.T @ yv)
    e = yv - X @ b
    g = X * e[:, None]
    S = g.T @ g
    for lag in range(1, lags + 1):
        w = 1 - lag / (lags + 1)
        for t in range(lag, n):
            S += w * (np.outer(g[t], g[t - lag]) + np.outer(g[t - lag], g[t]))
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ S @ inv))
    t = b / se
    return {"alpha": ppy * b[0], "alpha_se": ppy * se[0], "alpha_t": t[0], "alpha_p": 2 * stats.t.sf(abs(t[0]), n - k),
            "betas": dict(zip(data.columns, b[1:])), "beta_t": dict(zip(data.columns, t[1:])),
            "r2": 1 - e @ e / ((yv - yv.mean()) ** 2).sum(), "residual_vol": np.sqrt(e @ e / (n - k) * ppy), "n": n}


def reference_rolling(y, F, window):
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    rows = {}
    for end in range(window, len(data) + 1):
        part = data.iloc[end - window:end]
        X = np.column_stack([np.ones(window), part[list(F.columns)].to_numpy(float)])
        rows[part.index[-1]] = np.linalg.solve(X.T @ X, X.T @ part["__y__"].to_numpy(float))[1:]
    return pd.DataFrame(rows, index=list(F.columns)).T


def reference_holm(p, alpha=0.05):
    order = sorted(range(len(p)), key=lambda i: (p.iloc[i], i))
    out = [False] * len(p)
    for k, i in enumerate(order):
        if p.iloc[i] > alpha / (len(p) - k):
            break
        out[i] = True
    return out


def simulated(seed, n=120, ar=0.0, freq="ME"):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2014-01-31", periods=n, freq=freq)
    F = pd.DataFrame(rng.normal(0, 0.02, (n, 3)), index=dates, columns=["equity", "carry", "value"])
    F["value"] = 0.6 * F["equity"] + 0.8 * F["value"]
    e, shocks = np.zeros(n), rng.normal(0, 0.006, n)
    for t in range(n):
        e[t] = (ar * e[t - 1] if t else 0.0) + shocks[t]
    y = pd.Series(0.001 + 0.9 * F["equity"] - 0.3 * F["carry"] + 0.5 * F["value"] + e, index=dates)
    return y, F


def fitted(s, y, F, ppy, lags, label):
    got = s.call("exposures", y, F, ppy, lags)
    expect.true(isinstance(got, dict) and KEYS <= set(got),
                f"`exposures({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    for key in ("betas", "beta_t"):
        expect.true(isinstance(got[key], dict) and set(got[key]) == set(F.columns),
                    f'`exposures({label})["{key}"]` should map each factor column {sorted(F.columns)} to a number, but it is {short(got[key])}.')
    return got


def agree(s, y, F, ppy, lags, label, keys=("alpha", "alpha_se", "alpha_t", "alpha_p", "r2", "residual_vol")):
    got, ref = fitted(s, y, F, ppy, lags, label), reference(y, F, ppy, lags)
    expect.true(int(got["n"]) == ref["n"], f'`exposures({label})["n"]` should be {ref["n"]}, the dates all series share, but it is {short(got["n"])}.')
    for key in keys:
        expect.close(got[key], ref[key], kind="numerical", what=f'exposures({label})["{key}"]')
    for name in F.columns:
        expect.close(got["betas"][name], ref["betas"][name], kind="numerical", what=f'exposures({label})["betas"]["{name}"]')
        if "alpha_se" in keys:
            expect.close(got["beta_t"][name], ref["beta_t"][name], kind="numerical", what=f'exposures({label})["beta_t"]["{name}"]')


@check("Wrenfield on the six style factors, monthly", concept="port.alpha",
       feedback="All six factors in one regression on the months Wrenfield and every factor share, Newey-West with 3 "
       "lags, alpha times 12, p-values two-sided on n - k degrees of freedom.")
def wrenfield(s):
    agree(s, BOOKS["Wrenfield Smaller Companies Fund"], FACTORS[SIX], 12, 3, 'wrenfield_excess, factors[six], 12, 3')


@check("The flagship on the asset-class factors, daily", concept="port.beta_estimation",
       feedback="With lags = 0 the standard errors are White's; alpha and its standard error are annualised by 252, the "
       "residual volatility by the square root of 252.")
def flagship(s):
    agree(s, FLAGSHIP, ASSETS[["EQUITY", "BOND", "GOLD"]], 252, 0, 'flagship_excess, assets[["EQUITY", "BOND", "GOLD"]], 252, 0')


@check("Rolling loadings, window by window", concept="ds.pandas_rolling",
       feedback="On the common dates, fit the regression on every run of `window` consecutive dates, keep the loadings "
       "(not the intercept), and date each row by the last date of its window.")
def rolling(s):
    y, F = BOOKS["Vale Quality Equity"], FACTORS[SIX]
    got, ref = s.call("rolling_exposures", y, F, 36), reference_rolling(y, F, 36)
    expect.true(isinstance(got, pd.DataFrame), f"`rolling_exposures(...)` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(len(got), len(ref), what="len(rolling_exposures(quality_excess, factors[six], 36))")
    expect.equal(pd.Timestamp(got.index[0]), ref.index[0], what="rolling_exposures(quality_excess, factors[six], 36).index[0]")
    for day in (ref.index[0], ref.index[-1]):
        for name in SIX:
            expect.close(got.loc[day, name], ref.loc[day, name], kind="numerical", what=f'rolling_exposures(...).loc[{day.date()}, "{name}"]')


@check("Rolling loadings never look ahead", category="correctness", concept="stat.autocorrelated_errors",
       feedback="Each row may use data up to its own date. A window centred on its date, or dated by its first date, "
       "reports an exposure before the data for it existed.")
def rolling_lookahead(s):
    s.expect_no_lookahead("rolling_exposures", BOOKS["Vale Quality Equity"].dropna(), FACTORS[SIX], 36)


@check("Holm across four alphas", concept="stat.multiple_testing",
       feedback="Sort the p-values, compare the smallest with alpha / m, the next with alpha / (m - 1), and so on, "
       "stopping at the first that fails; report the decisions in the order given.")
def holm_basic(s):
    p = pd.Series({"Wrenfield": 0.011, "Core": 0.40, "Defensive": 0.016, "Quality": 0.012})
    got = s.call("holm", p)
    expect.true(isinstance(got, pd.Series), f"`holm(p_values)` should return a Series, but it returned {short(got)}.")
    expect.equal(list(got.index), list(p.index), what="list(holm(p_values).index)")
    expect.equal([bool(v) for v in got], reference_holm(p), what="list(holm(p_values))")


@check("Nothing passed in is changed", category="quality", concept="port.factor_models",
       feedback="Join into new tables; never add the portfolio as a column of the caller's factors.")
def no_mutation(s):
    s.expect_no_mutation("exposures", BOOKS["Vale Core Equity"].copy(), FACTORS[SIX].copy(), 12, 3)
    s.expect_no_mutation("holm", pd.Series({"a": 0.2, "b": 0.01}))


@check("Hidden check", hidden=True, category="numerical", concept="stat.autocorrelated_errors",
       feedback="A hidden check uses a portfolio whose residuals persist from one period to the next. Your standard "
       "errors did not match Newey-West with the lags given and Bartlett weights 1 - l/(lags + 1), with no small-sample "
       "factor; White's or the classical formula understate them when residuals persist.")
def persistent(s):
    y, F = simulated(20261250, ar=0.7)
    keys = ("alpha", "alpha_se", "alpha_t", "r2", "residual_vol")
    agree(s, y, F, 12, 3, "a portfolio with persistent residuals", keys=keys)
    agree(s, y, F, 12, 6, "the same portfolio with six lags", keys=keys)


@check("Hidden check", hidden=True, category="edge", concept="port.factor_models",
       feedback="A hidden check passes a portfolio and factors that start and end on different dates, with gaps, and "
       "factors in an unusual order. Use only the dates all of them share, and report each loading under its own name.")
def misaligned(s):
    y, F = simulated(20261251)
    y = y.iloc[7:].copy()
    y.iloc[[20, 21]] = np.nan
    F = F.iloc[:-5][["value", "carry", "equity"]].copy()
    F.iloc[40, 0] = np.nan
    agree(s, y, F, 12, 2, "a misaligned portfolio", keys=("alpha", "r2", "residual_vol"))


@check("Hidden check", hidden=True, category="edge", concept="stat.multiple_testing",
       feedback="A hidden check passes p-values in no particular order, including one exactly on a threshold and a set in "
       "which every hypothesis is rejected. Holm rejects while p is at most alpha / (m - k), and stops at the first that is not.")
def holm_edges(s):
    for p in (pd.Series([0.30, 0.0125, 0.02, 0.6], index=list("wxyz")), pd.Series([0.001, 0.002, 0.003], index=[7, 3, 5])):
        got = s.call("holm", p)
        expect.equal([bool(v) for v in got], reference_holm(p), what="holm(p_values) on a hidden set")
