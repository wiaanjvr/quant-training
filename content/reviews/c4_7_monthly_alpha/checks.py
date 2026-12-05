import numpy as np

from qcheck import check, expect, short

FUND = [-0.0298, 0.0830, -0.1029, -0.0007, 0.0324, 0.0030, 0.0458, 0.0484, -0.0293, 0.0791, -0.0023, 0.0249,
        -0.0708, 0.0534, 0.1120, -0.0626, 0.0836, -0.1341, 0.0535, 0.0753, 0.1065, -0.0630, -0.0382, -0.0230]
MARKET = [-0.0220, 0.0326, -0.0820, -0.0043, 0.0188, 0.0025, 0.0361, 0.0398, -0.0230, 0.0496, 0.0016, 0.0101,
          -0.0467, 0.0402, 0.0723, -0.0329, 0.0705, -0.0902, 0.0471, 0.0541, 0.0669, -0.0523, -0.0409, -0.0245]
BILLS = [0.0042, 0.0042, 0.0041, 0.0041, 0.0041, 0.0041, 0.0040, 0.0040, 0.0040, 0.0040, 0.0039, 0.0039,
         0.0039, 0.0039, 0.0038, 0.0038, 0.0038, 0.0038, 0.0037, 0.0037, 0.0037, 0.0037, 0.0036, 0.0036]
KEYS = {"alpha", "beta", "raw_intercept"}


def reference(fund, market, bills):
    """Normal equations, solved directly."""
    f, m, b = (np.array(v, float) for v in (fund, market, bills))
    out = {}
    for name, y, x in (("excess", f - b, m - b), ("raw", f, m)):
        X = np.column_stack([np.ones(len(x)), x])
        out[name] = np.linalg.solve(X.T @ X, X.T @ y)
    return {"alpha": 12 * out["excess"][0], "beta": out["excess"][1], "raw_intercept": 12 * out["raw"][0]}


def result(s, *args, label="fund, market, bills"):
    got = s.call("jensen", *args)
    expect.true(isinstance(got, dict) and set(got) == KEYS, f"`jensen({label})` should return a dict with the keys {sorted(KEYS)}, but it returned {short(got)}.")
    return got


@check("Jensen's alpha and beta from excess returns", concept="port.alpha",
       feedback="Subtract each month's bill return from the fund and from the market, regress with an intercept, and "
       "multiply the intercept by 12.")
def alpha_beta(s):
    got, ref = result(s, FUND, MARKET, BILLS), reference(FUND, MARKET, BILLS)
    expect.close(got["alpha"], ref["alpha"], kind="numerical", what='jensen(fund, market, bills)["alpha"]')
    expect.close(got["beta"], ref["beta"], kind="numerical", what='jensen(fund, market, bills)["beta"]')


@check("Dev's raw intercept, for comparison", concept="port.beta_estimation",
       feedback="Dev's number: regress the raw fund returns on the raw market returns and multiply the intercept by 12.")
def raw(s):
    got, ref = result(s, FUND, MARKET, BILLS), reference(FUND, MARKET, BILLS)
    expect.close(got["raw_intercept"], ref["raw_intercept"], kind="numerical", what='jensen(fund, market, bills)["raw_intercept"]')


@check("Another fund, with a beta below one", category="edge", concept="port.alpha",
       feedback="Nothing about this fund may be written into the function: alpha and beta come from whatever columns arrive.")
def other(s):
    rng = np.random.default_rng(20261217)
    m = list(np.round(0.006 + rng.normal(0, 0.035, 36), 4))
    b = [0.003] * 36
    f = list(np.round(0.004 + 0.6 * (np.array(m) - 0.003) + rng.normal(0, 0.006, 36), 4))
    got, ref = result(s, f, m, b, label="another fund"), reference(f, m, b)
    for key in KEYS:
        expect.close(got[key], ref[key], kind="numerical", what=f'jensen(another fund)["{key}"]')
