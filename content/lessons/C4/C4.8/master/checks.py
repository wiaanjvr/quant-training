import math

import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short
from screening import load, month_ends

FACTORS = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
FUND = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
HOLDINGS = pd.read_csv("wrenfield_holdings.csv", parse_dates=["date"])
EXCESS = FUND - FACTORS["RF"]
FIELDS = {"capm_alpha": "number", "capm_alpha_t": "number", "ff3_alpha": "number", "ff3_alpha_t": "number",
          "smb_beta": "number", "hml_beta": "number", "size_percentile": "number", "value_percentile": "number",
          "verdict": ("skill", "size and value", "cannot tell"), "explanation": "text"}


def reference(y, F, lags=3):
    """OLS by the normal equations; Newey-West written as an explicit double sum over scores."""
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    yv = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(yv)), data.to_numpy(float)])
    n, k = X.shape
    b = np.linalg.solve(X.T @ X, X.T @ yv)
    e = yv - X @ b
    g = X * e[:, None]
    S = np.zeros((k, k))
    for i in range(n):
        for j in range(n):
            lag = abs(i - j)
            if lag <= lags:
                S += (1 - lag / (lags + 1)) * np.outer(g[i], g[j])
    inv = np.linalg.inv(X.T @ X)
    se = math.sqrt((inv @ S @ inv)[0, 0])
    classical = math.sqrt(e @ e / (n - k) * inv[0, 0])
    return {"alpha": 12 * b[0], "alpha_se": 12 * se, "alpha_t": b[0] / se, "betas": dict(zip(data.columns, b[1:])),
            "r2": 1 - e @ e / ((yv - yv.mean()) ** 2).sum(), "n": n, "classical_t": b[0] / classical}


CAPM = reference(EXCESS, FACTORS[["MKT_RF"]])
FF3 = reference(EXCESS, FACTORS[["MKT_RF", "SMB", "HML"]])


def percentiles():
    """Caps and book-to-market by an as-of join on each company's filing frontier, ranked within each month end."""
    companies, filings, closes, fx = load()
    ends = month_ends(closes)
    f = filings.sort_values(["company_id", "published_on", "filing_id"])
    front = f[f["period_end"] >= f.groupby("company_id")["period_end"].cummax()]
    grid = pd.MultiIndex.from_product([ends, closes.columns], names=["date", "company_id"]).to_frame(index=False)
    q = pd.merge_asof(grid.sort_values("date"), front.sort_values(["published_on", "filing_id"]), left_on="date",
                      right_on="published_on", by="company_id").set_index(["date", "company_id"])
    caps = closes.loc[ends] * q["shares_m"].unstack().reindex(index=ends, columns=closes.columns)
    equity = q["total_equity_m"].unstack().reindex(index=ends, columns=closes.columns)
    rate = fx.loc[ends, companies["reporting_currency"].reindex(closes.columns)].to_numpy()
    bm = (equity * rate / caps).where(equity > 0)
    out = []
    for table in (caps, bm):
        ranks = table.rank(axis=1, pct=True)
        h = HOLDINGS.assign(rank=[ranks.at[d, c] for d, c in zip(HOLDINGS["date"], HOLDINGS["company_id"])])
        out.append(h.groupby("date").apply(lambda g: (g["rank"] * g["weight"]).sum() / g["weight"].sum(), include_groups=False).mean())
    return out


SIZE_PCT, VALUE_PCT = percentiles()


def simulated(seed, n=96, rho=0.6, ar=0.0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2015-01-31", periods=n, freq="ME")
    z = rng.multivariate_normal([0, 0, 0], [[1, 0, 0], [0, 1, rho], [0, rho, 1]], n)
    F = pd.DataFrame({"market": 0.006 + 0.045 * z[:, 0], "size": 0.002 + 0.015 * z[:, 1], "value": 0.004 + 0.02 * z[:, 2]}, index=dates)
    e = np.zeros(n)
    shocks = rng.normal(0, 0.01, n)
    for t in range(n):
        e[t] = (ar * e[t - 1] if t else 0) + shocks[t]
    y = 0.002 + 1.1 * F["market"] + 0.7 * F["size"] - 0.4 * F["value"] + e
    return y, F


def fitted(s, y, F, label):
    got = s.call("factor_alpha", y, F)
    expect.true(isinstance(got, dict) and {"alpha", "alpha_se", "alpha_t", "betas", "r2", "n"} <= set(got),
                f'`factor_alpha({label})` should return a dict with at least "alpha", "alpha_se", "alpha_t", "betas", "r2" and "n", but it returned {short(got)}.')
    expect.true(isinstance(got["betas"], dict) and set(got["betas"]) == set(F.columns),
                f'`factor_alpha({label})["betas"]` should map each factor column {sorted(F.columns)} to its coefficient, but it is {short(got["betas"])}.')
    return got


def agree(s, y, F, label, keys=("alpha", "alpha_se", "alpha_t", "r2")):
    got, ref = fitted(s, y, F, label), reference(y, F)
    for key in keys:
        expect.close(got[key], ref[key], kind="numerical", what=f'factor_alpha({label})["{key}"]')
    for name, value in ref["betas"].items():
        expect.close(got["betas"][name], value, kind="numerical", what=f'factor_alpha({label})["betas"]["{name}"]')
    return got


@check("Wrenfield against the three factors", concept="port.fama_french",
       feedback="One regression of Wrenfield's excess return on MKT_RF, SMB and HML together, on the months all four "
       "have, with Newey-West standard errors (3 lags, Bartlett weights 1 - l/4) and alpha times 12.")
def wrenfield_ff3(s):
    agree(s, EXCESS, FACTORS[["MKT_RF", "SMB", "HML"]], 'wrenfield_excess, factors[["MKT_RF", "SMB", "HML"]]')


@check("FINDINGS: the CAPM alpha", concept="port.security_market_line",
       feedback="The CAPM alpha is how far Wrenfield's mean excess return sits above the security market line at its "
       "beta: the intercept of its excess return regressed on MKT_RF alone, times 12, with a Newey-West t-statistic.")
def findings_capm(s):
    found = s.findings(FIELDS)
    expect.close(found["capm_alpha"], CAPM["alpha"], kind="numerical", what='FINDINGS["capm_alpha"]')
    expect.close(found["capm_alpha_t"], CAPM["alpha_t"], kind="numerical", what='FINDINGS["capm_alpha_t"]')


@check("FINDINGS: the three-factor alpha and loadings", concept="port.factor_models",
       feedback="One regression on MKT_RF, SMB and HML together, Newey-West t-statistics, alpha times 12.")
def findings_ff3(s):
    found = s.findings(FIELDS)
    for key, ref in (("ff3_alpha", FF3["alpha"]), ("ff3_alpha_t", FF3["alpha_t"]), ("smb_beta", FF3["betas"]["SMB"]),
                     ("hml_beta", FF3["betas"]["HML"])):
        expect.close(found[key], ref, kind="numerical", what=f'FINDINGS["{key}"]')


@check("FINDINGS: what the holdings say", concept="port.size_value",
       feedback="For each holdings month end, rank every company with a market cap (and, separately, every company "
       "with a book-to-market) with rank(pct=True), average the fund's holdings' ranks with its weights, then average "
       "over the month ends. Use the point-in-time tables from pit.py.")
def findings_holdings(s):
    found = s.findings(FIELDS)
    expect.close(found["size_percentile"], SIZE_PCT, tol=1e-9, what='FINDINGS["size_percentile"]')
    expect.close(found["value_percentile"], VALUE_PCT, tol=1e-9, what='FINDINGS["value_percentile"]')


@check("The verdict follows from the evidence", concept="port.alpha",
       feedback="Compare the alpha before and after SMB and HML enter, and look at where the holdings sit. When the "
       "returns load on size and value, the holdings are small and cheap, and the alpha disappears with the factors, "
       "what was the CAPM alpha?")
def verdict(s):
    found = s.findings(FIELDS)
    expect.true(found["verdict"] == "size and value",
                f'`FINDINGS["verdict"]` is {found["verdict"]!r}. The three-factor alpha is {FF3["alpha"]:.4f} with t = '
                f'{FF3["alpha_t"]:.2f}, against {CAPM["alpha"]:.4f} with t = {CAPM["alpha_t"]:.2f} for the CAPM.')


@check("report.md: findings and limitations, with the figures", concept="port.size_value",
       feedback="Your code must write report.md with sections headed Findings and Limitations (at least 30 words each), "
       "stating Wrenfield's CAPM alpha, its three-factor alpha and its SMB and HML loadings, each from the computed value.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the CAPM alpha": CAPM["alpha"], "the three-factor alpha": FF3["alpha"],
                               "the SMB loading": FF3["betas"]["SMB"], "the HML loading": FF3["betas"]["HML"]})


@check("Nothing passed in is changed", category="quality", concept="port.factor_models",
       feedback="Join into a new table; never add the fund as a column of the caller's factors or drop their rows in place.")
def no_mutation(s):
    s.expect_no_mutation("factor_alpha", EXCESS.copy(), FACTORS[["MKT_RF", "SMB", "HML"]].copy())


@check("Hidden check", hidden=True, category="correctness", concept="stat.multicollinearity",
       feedback="A hidden check uses a simulated fund on three factors, two of them strongly correlated, with months that "
       "do not all line up. Every loading must come from one regression on the months the fund and every factor share, "
       "each reported under its own column name.")
def correlated(s):
    y, F = simulated(20261230, rho=0.7)
    y = y.iloc[4:].copy()
    y.iloc[[10, 11]] = np.nan
    F = F.iloc[:-3].copy()
    F.iloc[20, 1] = np.nan
    agree(s, y, F[["value", "market", "size"]], "a simulated fund", keys=("alpha", "r2"))


@check("Hidden check", hidden=True, category="numerical", concept="stat.multiple_testing",
       feedback="A hidden check uses a fund whose residuals are strongly autocorrelated. Your alpha's standard error did "
       "not match Newey-West with 3 lags and Bartlett weights 1 - l/4 (no small-sample factor); the classical or White "
       "formula understates it when residuals persist.")
def newey_west(s):
    y, F = simulated(20261231, ar=0.6)
    ref = reference(y, F)
    expect.true(abs(ref["alpha_t"] / ref["classical_t"] - 1) > 0.15, "internal: the simulation should separate the two")
    agree(s, y, F, "a fund with autocorrelated residuals", keys=("alpha_se", "alpha_t"))


@check("Hidden check", hidden=True, category="edge", concept="port.factor_models",
       feedback="A hidden check passes a single factor column. The function must work for any number of columns, one "
       "included, and report each loading under its column's name.")
def one_factor(s):
    y, F = simulated(20261232)
    agree(s, y, F[["market"]], "one factor", keys=("alpha", "r2"))
