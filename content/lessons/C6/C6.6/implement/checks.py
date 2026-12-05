import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

NAV = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
FUNDS = NAV[["MWEI", "HAEF", "SGBE", "KGLD"]].pct_change().iloc[1:]
FUNDS.columns.name = None
FACTORS = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]
FLAGSHIP = pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10})
KEYS = ("loadings", "factor_cov", "specific", "r_squared")


def reference(returns, factors):
    """Independent route: one regression at a time through the normal equations, dates matched by index intersection."""
    dates = returns.dropna().index.intersection(factors.dropna().index)
    F = factors.loc[dates].to_numpy(float)
    X = np.column_stack([np.ones(len(dates)), F])
    out = {"loadings": {}, "specific": {}, "total": {}}
    for name in returns.columns:
        y = returns.loc[dates, name].to_numpy(float)
        coef = np.linalg.solve(X.T @ X, X.T @ y)
        e = y - X @ coef
        out["loadings"][name] = coef[1:]
        out["specific"][name] = np.sum((e - e.mean()) ** 2) / (len(y) - 1) * 252
        out["total"][name] = np.sum((y - y.mean()) ** 2) / (len(y) - 1) * 252
    Fc = F - F.mean(axis=0)
    out["factor_cov"] = Fc.T @ Fc / (len(dates) - 1) * 252
    out["B"] = np.array([out["loadings"][n] for n in returns.columns])
    out["d"] = np.array([out["specific"][n] for n in returns.columns])
    return out


def get_model(s, returns, factors, label):
    got = s.call("factor_model", returns, factors)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS),
                f"`factor_model({label})` should return a dict with the keys {', '.join(KEYS)}; it returned {short(got)}.")
    return got


def compare_frame(actual, expected, rows, cols, what, rel=1e-8):
    expect.true(isinstance(actual, pd.DataFrame), f"`{what}` should be a DataFrame; it is {short(actual)}.")
    expect.true(list(actual.index) == list(rows) and list(actual.columns) == list(cols),
                f"`{what}` should have rows {list(rows)} and columns {list(cols)}; it has {list(actual.index)} and {list(actual.columns)}.")
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            expect.close(float(actual.loc[r, c]), float(expected[i, j]), rel=rel, tol=1e-10, what=f"{what}.loc[{r!r}, {c!r}]")


@check("The four funds' loadings", concept="risk.factor_risk_model",
       feedback="Regress each fund on all three factors together, OLS with an intercept, on the dates both have; the loadings "
       "are the slopes, one row per holding and one column per factor.")
def loadings(s):
    model = get_model(s, FUNDS, FACTORS, "fund_returns, factors")
    ref = reference(FUNDS, FACTORS)
    compare_frame(model["loadings"], ref["B"], FUNDS.columns, FACTORS.columns, 'factor_model(...)["loadings"]')


@check("Factor covariance and specific variance, annualised", category="numerical", concept="port.beta_estimation",
       feedback="Both are sample (ddof=1) statistics on the common dates, multiplied by 252. The specific variance is the "
       "variance of the residuals, not RSS / (n - k).")
def covariances(s):
    model = get_model(s, FUNDS, FACTORS, "fund_returns, factors")
    ref = reference(FUNDS, FACTORS)
    compare_frame(model["factor_cov"], ref["factor_cov"], FACTORS.columns, FACTORS.columns, 'factor_model(...)["factor_cov"]')
    for i, name in enumerate(FUNDS.columns):
        expect.close(float(model["specific"][name]), ref["d"][i], rel=1e-8, tol=1e-12, what=f'factor_model(...)["specific"][{name!r}]')
        expect.close(float(model["r_squared"][name]), 1 - ref["d"][i] / ref["total"][name], rel=1e-8,
                     what=f'factor_model(...)["r_squared"][{name!r}]')


@check("Each holding's model variance is its own variance", concept="risk.factor_risk_model",
       feedback="model_covariance is B Sigma_f B' plus the specific variances on the diagonal. Its diagonal then equals each "
       "holding's sample variance (x 252) exactly; its off-diagonal entries come from the factors only.")
def model_cov(s):
    model = get_model(s, FUNDS, FACTORS, "fund_returns, factors")
    cov = s.call("model_covariance", model)
    ref = reference(FUNDS, FACTORS)
    expected = ref["B"] @ ref["factor_cov"] @ ref["B"].T + np.diag(ref["d"])
    compare_frame(cov, expected, FUNDS.columns, FUNDS.columns, "model_covariance(model)")
    for name in FUNDS.columns:
        expect.close(float(cov.loc[name, name]), ref["total"][name], rel=1e-8, what=f"model_covariance(model).loc[{name!r}, {name!r}]")


@check("Only the dates where everything has a value", category="edge", concept="la.covariance_matrix",
       feedback="A holding that starts later, or a factor missing a day, must shrink the sample for every regression and for "
       "the factor covariance alike: join on the common dates and drop rows with a gap before estimating anything.")
def common_dates(s):
    returns = FUNDS.copy()
    returns.iloc[:40, 1] = np.nan
    factors = FACTORS.drop(FACTORS.index[[100, 101, 300]])
    model = get_model(s, returns, factors, "returns with a late start, factors with gaps")
    ref = reference(returns, factors)
    compare_frame(model["loadings"], ref["B"], returns.columns, factors.columns, 'factor_model(...)["loadings"]')
    compare_frame(model["factor_cov"], ref["factor_cov"], factors.columns, factors.columns, 'factor_model(...)["factor_cov"]')


def ref_contrib(weights, cov):
    w = np.array([float(weights.get(n, 0.0)) for n in cov.index])
    S = cov.to_numpy(float)
    sigma = math.sqrt(w @ S @ w)
    marginal = S @ w / sigma
    return w, marginal, w * marginal, sigma


def compare_contrib(s, weights, cov, label):
    got = s.call("risk_contributions", weights, cov)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == list(cov.index)
                and {"weight", "marginal", "component", "share"} <= set(got.columns),
                f"`risk_contributions({label})` should return a DataFrame indexed like cov, with columns weight, marginal, "
                f"component and share; it returned {short(got)}.")
    w, marginal, comp, sigma = ref_contrib(weights, cov)
    for i, name in enumerate(cov.index):
        expect.close(float(got.loc[name, "weight"]), w[i], tol=1e-12, what=f"risk_contributions({label}).loc[{name!r}, 'weight']")
        expect.close(float(got.loc[name, "marginal"]), marginal[i], rel=1e-9, tol=1e-12, what=f"risk_contributions({label}).loc[{name!r}, 'marginal']")
        expect.close(float(got.loc[name, "component"]), comp[i], rel=1e-9, tol=1e-12, what=f"risk_contributions({label}).loc[{name!r}, 'component']")
        expect.close(float(got.loc[name, "share"]), comp[i] / sigma, rel=1e-9, tol=1e-12, what=f"risk_contributions({label}).loc[{name!r}, 'share']")
    expect.close(float(got["component"].sum()), sigma, rel=1e-9, what=f"risk_contributions({label})['component'].sum()")
    return got


@check("The flagship's components add up to its volatility", concept="risk.risk_decomposition",
       feedback="sigma = sqrt(w' Sigma w); marginal = (Sigma w) / sigma; component = weight x marginal; share = component / "
       "sigma. The components must add up to sigma exactly.")
def flagship(s):
    compare_contrib(s, FLAGSHIP, FUNDS.cov() * 252, "flagship, fund_cov")


@check("A marginal contribution is what a small bump does", concept="risk.marginal_contribution",
       feedback="Adding a little weight h to one holding changes sigma by about h x its marginal contribution. If yours "
       "disagrees with a recomputed volatility, the marginal is not (Sigma w)_i / sigma.")
def bump(s):
    cov = FUNDS.cov() * 252
    got = s.call("risk_contributions", FLAGSHIP, cov)
    w0 = FLAGSHIP.reindex(cov.index)
    base = math.sqrt(w0 @ cov @ w0)
    for name in ("HAEF", "SGBE"):
        w1 = w0.copy()
        w1[name] += 1e-7
        expect.close(float(got.loc[name, "marginal"]), (math.sqrt(w1 @ cov @ w1) - base) / 1e-7, rel=1e-4,
                     what=f"risk_contributions(flagship, cov).loc[{name!r}, 'marginal'] against a bumped volatility")


@check("Weights by name, a hedge, and a name with no risk figures", category="edge", concept="la.matrix_multiplication",
       feedback="Match weights to the covariance by label (reindex, missing names weigh zero), allow negative weights, and "
       "raise KeyError for a weight whose name the covariance does not have.")
def by_name(s):
    cov = FUNDS.cov() * 252
    hedged = pd.Series({"KGLD": 0.10, "HAEF": 0.90, "MWEI": -0.30})
    got = compare_contrib(s, hedged, cov, "a hedged book in another order")
    expect.true(float(got.loc["MWEI", "component"]) < 0, "A short position in the index fund should reduce risk: its component should be negative.")
    expect.raises(KeyError, s.fn("risk_contributions"), pd.Series({"MWEI": 0.5, "ZZZZ": 0.5}), cov,
                  what="risk_contributions(weights with an unknown name, cov)")


@check("The factor split adds up to the model's volatility", concept="risk.factor_risk_model",
       feedback="b = B' w; factor k's component is b_k (Sigma_f b)_k / sigma_M and the specific one sum(w_i^2 d_i) / sigma_M, "
       "with sigma_M the model's volatility (not the sample one). Index the Series by the factors in order, then 'specific'.")
def factor_split(s):
    model = get_model(s, FUNDS, FACTORS, "fund_returns, factors")
    got = s.call("factor_contributions", pd.Series({"SGBE": 0.35, "KGLD": 0.10, "MWEI": 0.40, "HAEF": 0.15}), model)
    ref = reference(FUNDS, FACTORS)
    w = FLAGSHIP.reindex(FUNDS.columns).to_numpy(float)
    b = ref["B"].T @ w
    spec = float((w ** 2 * ref["d"]).sum())
    sigma = math.sqrt(b @ ref["factor_cov"] @ b + spec)
    expected = list(b * (ref["factor_cov"] @ b) / sigma) + [spec / sigma]
    names = list(FACTORS.columns) + ["specific"]
    expect.true(isinstance(got, pd.Series) and list(got.index) == names,
                f"`factor_contributions(flagship, model)` should be a Series indexed {names}; it is {short(got)}.")
    for name, value in zip(names, expected):
        expect.close(float(got[name]), value, rel=1e-8, tol=1e-12, what=f"factor_contributions(flagship, model)[{name!r}]")
    expect.close(float(got.sum()), sigma, rel=1e-9, what="factor_contributions(flagship, model).sum()")


@check("Nothing it is given changes", category="quality", concept="risk.risk_decomposition",
       feedback="Build new objects; join, reindex and fill copies, never the frames and Series you were given.")
def no_mutation(s):
    s.expect_no_mutation("factor_model", FUNDS.copy(), FACTORS.copy())
    s.expect_no_mutation("risk_contributions", pd.Series({"MWEI": 0.6, "SGBE": 0.4}), FUNDS.cov() * 252)
