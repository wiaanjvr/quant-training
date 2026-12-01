import numpy as np

from qcheck import check, expect, short

ASSETS = [842, 861, 875, 868, 890, 912, 905, 931, 948, 940, 963, 987]
FEES = [9955, 10062, 10262, 10240, 10378, 10611, 10591, 10753, 10998, 10870, 11156, 11356]
KEYS = {"fixed", "rate_bp", "rate_se_bp", "r2"}


def reference(assets, fees):
    """The normal equations, solved directly."""
    x, y = np.asarray(assets, float), np.asarray(fees, float)
    X = np.column_stack([np.ones(len(x)), x])
    coef = np.linalg.solve(X.T @ X, X.T @ y)
    e = y - X @ coef
    var = e @ e / (len(x) - 2) * np.linalg.inv(X.T @ X)
    return {"fixed": coef[0], "rate_bp": coef[1] / 100, "rate_se_bp": np.sqrt(var[1, 1]) / 100,
            "r2": 1 - e @ e / ((y - y.mean()) ** 2).sum()}


def terms(s, assets, fees, label):
    got = s.call("fee_terms", assets, fees)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`fee_terms({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


@check("The fixed charge and the rate", concept="stat.ols",
       feedback="Regress the fees on the assets with an intercept. The intercept is the fixed charge in GBP; the slope is "
       "GBP per GBP million of assets, and one basis point of GBP 1 million is GBP 100.")
def terms_year(s):
    got, ref = terms(s, ASSETS, FEES, "assets_m, fees"), reference(ASSETS, FEES)
    expect.close(got["fixed"], ref["fixed"], kind="numerical", what='fee_terms(assets_m, fees)["fixed"]')
    expect.close(got["rate_bp"], ref["rate_bp"], kind="numerical", what='fee_terms(assets_m, fees)["rate_bp"]')


@check("The rate's standard error and R-squared", concept="stat.coefficient_inference",
       feedback="The slope's classical standard error uses the residual variance on n - 2 degrees of freedom; express it "
       "in basis points like the slope itself.")
def precision(s):
    got, ref = terms(s, ASSETS, FEES, "assets_m, fees"), reference(ASSETS, FEES)
    expect.close(got["rate_se_bp"], ref["rate_se_bp"], kind="numerical", what='fee_terms(assets_m, fees)["rate_se_bp"]')
    expect.close(got["r2"], ref["r2"], kind="numerical", what='fee_terms(assets_m, fees)["r2"]')


@check("Another custodian's half year", category="edge", concept="stat.ols",
       feedback="The function must use the figures it is given: six months of a different custodian's invoices.")
def other(s):
    assets, fees = [410, 455, 430, 470, 495, 520], [3020, 3260, 3180, 3330, 3500, 3610]
    got, ref = terms(s, assets, fees, "six other months"), reference(assets, fees)
    for key in sorted(KEYS):
        expect.close(got[key], ref[key], kind="numerical", what=f'fee_terms(six other months)["{key}"]')
