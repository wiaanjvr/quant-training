import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

FACTORS = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
RETURNS = pd.read_csv("strategies_returns.csv", parse_dates=["date"]).pivot(index="date", columns="strategy", values="return")
EXCESS = RETURNS.sub(FACTORS["RF"], axis=0)
SIX = ["MKT_RF", "SMB", "HML", "MOM", "QUAL", "LOWVOL"]
FIELDS = {"qual_premium": "number", "qual_premium_t": "number", "qual_worst_12m": "number", "quality_loading": "number",
          "quality_loading_t": "number", "core_quality_loading": "number", "quality_tilt_contribution": "number",
          "rolling_quality_min": "number", "rolling_quality_max": "number", "measurable_tilt": "bool",
          "reliable_premium": "bool", "explanation": "text"}


def fit(y, F, lags=3):
    """Normal equations; Newey-West as a double sum over pairs of months within 3 of each other."""
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    yv = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(yv))] + [data[c].to_numpy(float) for c in data.columns])
    b = np.linalg.solve(X.T @ X, X.T @ yv)
    g = X * (yv - X @ b)[:, None]
    n, k = X.shape
    S = np.zeros((k, k))
    for i in range(n):
        for j in range(max(0, i - lags), min(n, i + lags + 1)):
            S += (1 - abs(i - j) / (lags + 1)) * np.outer(g[i], g[j])
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ S @ inv))
    return dict(zip(["alpha"] + list(data.columns), zip(b, b / se))), data.index


def reference_rolling(y, F, name, window):
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    out = {}
    for end in range(window, len(data) + 1):
        part = data.iloc[end - window:end]
        X = np.column_stack([np.ones(window), part[list(F.columns)].to_numpy(float)])
        b = np.linalg.solve(X.T @ X, X.T @ part["__y__"].to_numpy(float))
        out[part.index[-1]] = b[1 + list(F.columns).index(name)]
    return pd.Series(out)


_qual = FACTORS["QUAL"].dropna()
PREMIUM, _ = fit(_qual, pd.DataFrame(index=_qual.index))
QUALITY, QUALITY_MONTHS = fit(EXCESS["Vale Quality Equity"], FACTORS[SIX])
CORE, _ = fit(EXCESS["Vale Core Equity"], FACTORS[SIX])
ROLLING = reference_rolling(EXCESS["Vale Quality Equity"], FACTORS[SIX], "QUAL", 36)
WORST = min(math.prod(1 + v for v in _qual.iloc[i:i + 12]) - 1 for i in range(len(_qual) - 11))


def simulated(seed, n=90):
    """A strategy whose QUAL-like loading jumps from 0.2 to 1.0 halfway through."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2016-01-31", periods=n, freq="ME")
    F = pd.DataFrame(rng.normal(0, 0.02, (n, 3)), index=dates, columns=["mkt", "quality", "size"])
    F["size"] = 0.5 * F["quality"] + F["size"]
    tilt = np.where(np.arange(n) < n // 2, 0.2, 1.0)
    y = pd.Series(0.001 + 1.0 * F["mkt"] + tilt * F["quality"] + 0.3 * F["size"] + rng.normal(0, 0.004, n), index=dates)
    return y, F


def series(s, *args, label):
    got = s.call("rolling_loading", *args)
    expect.true(isinstance(got, pd.Series), f"`rolling_loading({label})` should return a Series, but it returned {short(got)}.")
    return got


def agree_rolling(s, y, F, name, window, label):
    got, ref = series(s, y, F, name, window, label=label), reference_rolling(y, F, name, window)
    expect.equal(len(got), len(ref), what=f"len(rolling_loading({label}))")
    expect.equal(pd.Timestamp(got.index[0]), ref.index[0], what=f"rolling_loading({label}).index[0]")
    for day in (ref.index[0], ref.index[len(ref) // 2], ref.index[-1]):
        expect.close(got.loc[day], ref.loc[day], kind="numerical", what=f"rolling_loading({label})[{day.date()}]")


@check("Vale Quality Equity's rolling quality loading", concept="port.quality_factor",
       feedback="On the months the strategy and all six factors share, fit the regression on each run of 36 consecutive "
       "months, keep the coefficient of QUAL, and date it by the last month of the window.")
def rolling_quality(s):
    agree_rolling(s, EXCESS["Vale Quality Equity"], FACTORS[SIX], "QUAL", 36, 'quality_excess, factors[six], "QUAL"')


@check("A rolling loading uses no later month", category="correctness", concept="ds.pandas_rolling",
       feedback="Each value may use returns up to its own date. A centred window, or a window that ends after its date, "
       "lets later months into an exposure reported as known.")
def rolling_lookahead(s):
    s.expect_no_lookahead("rolling_loading", EXCESS["Vale Quality Equity"].dropna(), FACTORS[SIX], "QUAL", 36)


@check("FINDINGS: what quality has paid, and its worst year", concept="stat.economic_significance",
       feedback="QUAL's mean and Newey-West t come from QUAL alone, on its own months (a regression on a constant); its "
       "worst year is the lowest product of 1 + r over 12 consecutive months, minus 1.")
def findings_premium(s):
    found = s.findings(FIELDS)
    expect.close(found["qual_premium"], 12 * PREMIUM["alpha"][0], kind="numerical", what='FINDINGS["qual_premium"]')
    expect.close(found["qual_premium_t"], PREMIUM["alpha"][1], kind="numerical", what='FINDINGS["qual_premium_t"]')
    expect.close(found["qual_worst_12m"], WORST, kind="numerical", what='FINDINGS["qual_worst_12m"]')


@check("FINDINGS: the tilt and what it added", concept="port.fama_french",
       feedback="Each strategy's excess return regressed on all six factors at once, Newey-West t-statistics; the tilt's "
       "contribution is the QUAL loading times QUAL's mean times 12 over that regression's months.")
def findings_tilt(s):
    found = s.findings(FIELDS)
    expect.close(found["quality_loading"], QUALITY["QUAL"][0], kind="numerical", what='FINDINGS["quality_loading"]')
    expect.close(found["quality_loading_t"], QUALITY["QUAL"][1], kind="numerical", what='FINDINGS["quality_loading_t"]')
    expect.close(found["core_quality_loading"], CORE["QUAL"][0], kind="numerical", what='FINDINGS["core_quality_loading"]')
    contribution = QUALITY["QUAL"][0] * 12 * FACTORS.loc[QUALITY_MONTHS, "QUAL"].mean()
    expect.close(found["quality_tilt_contribution"], contribution, kind="numerical", what='FINDINGS["quality_tilt_contribution"]')
    expect.close(found["rolling_quality_min"], ROLLING.min(), kind="numerical", what='FINDINGS["rolling_quality_min"]')
    expect.close(found["rolling_quality_max"], ROLLING.max(), kind="numerical", what='FINDINGS["rolling_quality_max"]')


@check("The two answers follow from the evidence", concept="port.quality_factor",
       feedback="A tilt is measurable when the loading is many standard errors from zero; a premium is reliable when the "
       "factor's own mean is. Read each t-statistic for its own question.")
def booleans(s):
    found = s.findings(FIELDS)
    expect.true(found["measurable_tilt"] is True or bool(found["measurable_tilt"]),
                f'`FINDINGS["measurable_tilt"]`: Vale Quality Equity\'s QUAL loading has t = {QUALITY["QUAL"][1]:.1f}.')
    expect.true(not bool(found["reliable_premium"]),
                f'`FINDINGS["reliable_premium"]`: QUAL\'s mean has a Newey-West t of {PREMIUM["alpha"][1]:.2f}.')


@check("report.md: findings and limitations, with the figures", concept="stat.economic_significance",
       feedback="Your code must write report.md with sections headed Findings and Limitations (at least 30 words each), "
       "stating QUAL's annual premium, its t-statistic, Vale Quality Equity's QUAL loading and QUAL's worst 12 months, "
       "each written from the computed value.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"QUAL's annual premium": 12 * PREMIUM["alpha"][0], "its t-statistic": PREMIUM["alpha"][1],
                               "Vale Quality Equity's QUAL loading": QUALITY["QUAL"][0], "QUAL's worst 12 months": WORST})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_rolling",
       feedback="Align into a new table; never add the strategy as a column of the caller's factors.")
def no_mutation(s):
    s.expect_no_mutation("rolling_loading", EXCESS["Vale Quality Equity"].copy(), FACTORS[SIX].copy(), "QUAL", 36)


@check("Hidden check", hidden=True, category="correctness", concept="port.factor_crowding",
       feedback="A hidden check uses a simulated strategy whose tilt changes halfway through, with factors that overlap. "
       "Your rolling loading did not match the regression on all factors over each window: fit every factor together, "
       "window by window, and keep only the named one's coefficient.")
def changing_tilt(s):
    y, F = simulated(20261241)
    agree_rolling(s, y, F, "quality", 36, 'a simulated strategy, its factors, "quality", 36')


@check("Hidden check", hidden=True, category="edge", concept="ds.pandas_rolling",
       feedback="A hidden check passes a strategy and factors that start and end in different months, with a gap. The "
       "windows run over the months all of them share, and the window length is the argument, not a fixed 36.")
def misaligned(s):
    y, F = simulated(20261242)
    y = y.iloc[5:].copy()
    y.iloc[30] = np.nan
    F = F.iloc[:-4]
    agree_rolling(s, y, F[["size", "mkt", "quality"]], "size", 30, 'a misaligned strategy, its factors, "size", 30')
