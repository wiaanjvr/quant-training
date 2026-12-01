import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

_navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
SGBE = _navs["SGBE"].pct_change()
MARKET = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
_c = pd.read_csv("yield_curves.csv", parse_dates=["date"])
DY = _c[(_c["currency"] == "USD") & (_c["tenor"] == "10Y")].set_index("date")["yield"].diff()
FIELDS = {"alpha_vs_index": "number", "alpha_t_vs_index": "number", "residual_yield_correlation": "number",
          "equity_beta_with_yields": "number", "alpha_with_yields": "number", "r2_with_yields": "number",
          "alpha_is_skill": "bool", "explanation": "text"}


def reference(asset, factors):
    """Frisch-Waugh, factor by factor: each coefficient from residualised series, then the intercept from the means.
    A route independent of solving the full normal equations at once."""
    data = factors.join(asset.rename("__y__"), how="inner").dropna()
    y = data.pop("__y__").to_numpy(float)
    F = data.to_numpy(float)
    n, m = F.shape
    Fc, yc = F - F.mean(axis=0), y - y.mean()
    coef = []
    for j in range(m):
        others = np.delete(Fc, j, axis=1)
        if m > 1:
            proj = others @ np.linalg.pinv(others)
            fj, yj = Fc[:, j] - proj @ Fc[:, j], yc - proj @ yc
        else:
            fj, yj = Fc[:, j], yc
        coef.append((fj @ yj) / (fj @ fj))
    coef = np.array(coef)
    a = y.mean() - F.mean(axis=0) @ coef
    e = y - a - F @ coef
    X = np.column_stack([np.ones(n), F])
    se_a = math.sqrt(e @ e / (n - m - 1) * np.linalg.inv(X.T @ X)[0, 0])
    return {"alpha": 252 * a, "alpha_t": a / se_a, "betas": dict(zip(data.columns, coef)),
            "r2": 1 - e @ e / (yc @ yc), "residuals": pd.Series(e, index=data.index)}


def fitted(s, asset, factors, label):
    got = s.call("factor_regression", asset, factors)
    expect.true(isinstance(got, dict) and {"alpha", "alpha_t", "betas", "r2"} <= set(got),
                f"`factor_regression({label})` should return a dict with at least \"alpha\", \"alpha_t\", \"betas\" and \"r2\", but it returned {short(got)}.")
    expect.true(isinstance(got["betas"], dict) and set(got["betas"]) == set(factors.columns),
                f'`factor_regression({label})["betas"]` should map each factor\'s column name {sorted(factors.columns)} to its coefficient, but it is {short(got["betas"])}.')
    return got


def agree(s, asset, factors, label):
    got, ref = fitted(s, asset, factors, label), reference(asset, factors)
    for key in ("alpha", "alpha_t", "r2"):
        expect.close(got[key], ref[key], kind="numerical", what=f'factor_regression({label})["{key}"]')
    for name, value in ref["betas"].items():
        expect.close(got["betas"][name], value, kind="numerical", what=f'factor_regression({label})["betas"]["{name}"]')
    return got


def simulated(seed, n=750, corr=0.7):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2016-01-04", periods=n)
    shocks = rng.multivariate_normal([0, 0], [[1, corr], [corr, 1]], n)
    f1, f2 = 0.0003 + 0.01 * shocks[:, 0], 0.0004 * shocks[:, 1]
    asset = 0.12 / 252 + 0.8 * f1 - 9.0 * f2 + rng.normal(0, 0.004, n)
    return pd.Series(asset, index=dates), pd.Series(f1, index=dates), pd.Series(f2, index=dates)


@check("SGBE against the index alone", concept="stat.coefficient_inference",
       feedback="With one factor this is the market model: the intercept times 252, the intercept over its classical "
       "standard error, the slope by the factor's name, and R-squared.")
def sgbe_alone(s):
    agree(s, SGBE, MARKET.to_frame("market"), "sgbe, market as a one-column DataFrame")


@check("SGBE against the index and the yield change", concept="stat.ols",
       feedback="Fit both factors in one regression on the dates where SGBE, the index and the yield change all have "
       "a value. The yield change has no value on the first day.")
def sgbe_both(s):
    agree(s, SGBE, pd.DataFrame({"market": MARKET, "d10y": DY}), "sgbe, market and yield change")


@check("FINDINGS: the scorecard's alpha, and where it came from", concept="stat.residual_analysis",
       feedback="Each figure must reproduce: the one-factor alpha and t, the correlation of that fit's residuals with the "
       "10-year yield's daily change on the same dates, and the two-factor coefficient, alpha and R-squared. A passive "
       "bond fund's leftover against a share index is not skill.")
def findings(s):
    found = s.findings(FIELDS)
    one = reference(SGBE, MARKET.to_frame("market"))
    two = reference(SGBE, pd.DataFrame({"market": MARKET, "d10y": DY}))
    corr = one["residuals"].corr(DY)
    expect.close(found["alpha_vs_index"], one["alpha"], kind="numerical", what='FINDINGS["alpha_vs_index"]')
    expect.close(found["alpha_t_vs_index"], one["alpha_t"], kind="numerical", what='FINDINGS["alpha_t_vs_index"]')
    expect.close(found["residual_yield_correlation"], corr, tol=1e-6, what='FINDINGS["residual_yield_correlation"]')
    expect.close(found["equity_beta_with_yields"], two["betas"]["market"], tol=1e-6, what='FINDINGS["equity_beta_with_yields"]')
    expect.close(found["alpha_with_yields"], two["alpha"], kind="numerical", what='FINDINGS["alpha_with_yields"]')
    expect.close(found["r2_with_yields"], two["r2"], kind="numerical", what='FINDINGS["r2_with_yields"]')
    expect.true(not bool(found["alpha_is_skill"]),
                '`FINDINGS["alpha_is_skill"]`: can a passive government bond fund show skill against a share index it never tried to beat?')


@check("Three factors, and a factor list of one", category="edge", concept="stat.ols",
       feedback="Any number of factor columns: the design matrix is a column of ones followed by one column per factor, "
       "and every coefficient comes from the same fit.")
def three(s):
    asset, f1, f2 = simulated(20261272)
    f3 = pd.Series(np.random.default_rng(20261273).normal(0, 0.01, len(f1)), index=f1.index)
    agree(s, asset, pd.DataFrame({"equity": f1, "rates": f2, "noise": f3}), "a fund and three factors")
    agree(s, asset, f1.to_frame("equity"), "a fund and one factor")


@check("Nothing passed in is changed", category="quality", concept="stat.ols",
       feedback="Join into a new DataFrame; never add the asset as a column of the caller's factors or drop their rows in place.")
def no_mutation(s):
    factors = pd.DataFrame({"market": MARKET, "d10y": DY})
    s.expect_no_mutation("factor_regression", SGBE.copy(), factors.copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.ols",
       feedback="A hidden fund has known exposures to two strongly correlated factors. Your coefficients were wrong: "
       "with correlated factors, one-at-a-time regressions credit each factor with part of the other's effect. Fit "
       "every factor in one regression so that each coefficient holds the others fixed.")
def correlated(s):
    asset, f1, f2 = simulated(20261274)
    agree(s, asset, pd.DataFrame({"equity": f1, "rates": f2}), "a fund with two correlated factors")


@check("Hidden check", hidden=True, category="edge", concept="stat.ols",
       feedback="A hidden case passes the factors with unusual names in an unusual order. Each coefficient must be "
       "reported under its own factor's name, whatever the column order.")
def names(s):
    asset, f1, f2 = simulated(20261275)
    agree(s, asset, pd.DataFrame({"z_rates": f2, "a_equity": f1}), "factors named and ordered differently")


@check("Hidden check", hidden=True, category="edge", concept="stat.coefficient_inference",
       feedback="A hidden case gives a fund that starts later than its factors, a factor with missing days, and a fund "
       "with a missing day of its own. Use only the dates on which the fund and every factor have a value, matched by "
       "date, never by position.")
def dates(s):
    asset, f1, f2 = simulated(20261276)
    asset = asset.iloc[60:].copy()
    asset.iloc[100] = np.nan
    f2 = f2.copy()
    f2.iloc[[5, 300, 301, 640]] = np.nan
    agree(s, asset, pd.DataFrame({"equity": f1, "rates": f2}), "a fund and factors with different dates")
