import numpy as np
import pandas as pd
from scipy import stats

from qcheck import check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
LIB = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
FIVE = ["MKT_RF", "SMB", "HML", "QUAL", "MOM"]
FIELDS = {"factor_mean": "number", "factor_t": "number", "alpha": "number", "alpha_t": "number", "alpha_low": "number",
          "alpha_high": "number", "r2": "number", "qual_loading": "number", "qual_t": "number", "smb_loading": "number",
          "is_new": "bool", "explanation": "text"}


def ref_factor(frame, column):
    """Masks and dot products, date by date, with numpy percentiles."""
    out = {}
    for d in sorted(frame["date"].unique()):
        day = frame[frame["date"] == d]
        cap = day["mcap"].to_numpy(float)
        small = cap <= np.median(cap)
        sig = day[column].to_numpy(float)
        has = ~np.isnan(sig)
        lo, hi = np.percentile(sig[has], [30, 70])
        r = day["next_return"].to_numpy(float)

        def vw(mask):
            return np.dot(r[mask], cap[mask]) / cap[mask].sum()
        sl, sh = vw(has & small & (sig <= lo)), vw(has & small & (sig >= hi))
        bl, bh = vw(has & ~small & (sig <= lo)), vw(has & ~small & (sig >= hi))
        out[day["return_date"].iloc[0]] = (sh + bh) / 2 - (sl + bl) / 2
    return pd.Series(out).sort_index()


def ref_span(y, F, lags=3):
    data = pd.concat([y.rename("__y__"), F], axis=1).dropna()
    yv = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(yv)), data.to_numpy(float)])
    n, k = X.shape
    b = np.linalg.solve(X.T @ X, X.T @ yv)
    g = X * (yv - X @ b)[:, None]
    S = np.zeros((k, k))
    for i in range(n):
        for j in range(max(0, i - lags), min(n, i + lags + 1)):
            S += (1 - abs(i - j) / (lags + 1)) * np.outer(g[i], g[j])
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ S @ inv))
    q = stats.t.ppf(0.975, n - k)
    e = yv - X @ b
    return {"alpha": 12 * b[0], "alpha_t": b[0] / se[0], "alpha_low": 12 * (b[0] - q * se[0]), "alpha_high": 12 * (b[0] + q * se[0]),
            "betas": dict(zip(data.columns, b[1:])), "betas_t": dict(zip(data.columns, b[1:] / se[1:])),
            "r2": 1 - e @ e / ((yv - yv.mean()) @ (yv - yv.mean())), "months": n}


def nw_mean_t(x, lags=3):
    x = np.asarray(x, float)
    n, e = len(x), x - x.mean()
    s = sum((1 - abs(i - j) / (lags + 1)) * e[i] * e[j] for i in range(n) for j in range(max(0, i - lags), min(n, i + lags + 1)))
    return x.mean() / np.sqrt(s / n ** 2)


FOUNDER = ref_factor(PANEL, "signal")
SPAN = ref_span(FOUNDER, LIB[FIVE])


def factor(s, frame, column, label):
    got = s.call("factor_from_signal", frame, column)
    expect.true(isinstance(got, pd.Series), f"`factor_from_signal({label})` should return a Series, but it returned {short(got)}.")
    ref = ref_factor(frame, column)
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index), f"`factor_from_signal({label})` should be indexed by return_date, in order.")
    bad = ~np.isclose(got.to_numpy(float), ref.to_numpy(float), rtol=1e-9, atol=1e-12)
    expect.true(not bad.any(), f"`factor_from_signal({label})` differs from the 2x3 construction in {int(bad.sum())} month(s), "
                f"the first earned {pd.Timestamp(ref.index[int(np.argmax(bad))]).date() if bad.any() else ''}.")


def span(s, y, F, label, lags=3):
    got = s.call("spanning", y, F, lags=lags)
    keys = ["alpha", "alpha_t", "alpha_low", "alpha_high", "betas", "betas_t", "r2", "months"]
    expect.true(isinstance(got, dict) and all(k in got for k in keys), f"`spanning({label})` should return a dict with {keys}; it returned {short(got)}.")
    ref = ref_span(y, F, lags)
    for k in ("alpha", "alpha_t", "alpha_low", "alpha_high", "r2", "months"):
        expect.close(got[k], ref[k], kind="numerical", what=f'spanning({label})["{k}"]')
    for name in F.columns:
        expect.close(got["betas"][name], ref["betas"][name], kind="numerical", what=f'spanning({label})["betas"][{name!r}]')
        expect.close(got["betas_t"][name], ref["betas_t"][name], kind="numerical", what=f'spanning({label})["betas_t"][{name!r}]')


@check("factor_from_signal: the founder factor", concept="qr.factor_spanning",
       feedback="On each date: size breakpoint at the median mcap of every row; signal breakpoints at the 30th and 70th "
       "percentiles among rows with the signal; four corners weighted by mcap; 1/2 (SH + BH) - 1/2 (SL + BL), dated by return_date.")
def founder_factor(s):
    factor(s, PANEL, "signal", 'panel, "signal"')


@check("No look-ahead: a month's factor return uses only that month's formation data", concept="qr.look_ahead_bias",
       feedback="The auditor cuts the panel at probe dates. A factor return that moves used a breakpoint or a weight from "
       "later dates: percentiles or medians computed over the whole history instead of one date.")
def auditor(s):
    s.expect_no_lookahead("factor_from_signal", PANEL[["date", "return_date", "mcap", "next_return", "signal"]].copy(),
                          "signal", date_column="date")


@check("spanning: the founder factor against the library", concept="port.fama_french",
       feedback="All factors at once with an intercept, on the common months; Newey-West standard errors (3 lags, Bartlett, "
       "no small-sample factor); alpha times 12; the interval on n - k degrees of freedom.")
def founder_span(s):
    span(s, FOUNDER, LIB[FIVE], "founder, library[five factors]")


@check("FINDINGS: the factor and its alpha", concept="qr.factor_spanning",
       feedback="The factor's mean times 12 and the Newey-West t of its mean (all its months); then the spanning "
       "regression on MKT_RF, SMB, HML, QUAL and MOM.")
def findings_alpha(s):
    f = s.findings(FIELDS)
    expect.close(f["factor_mean"], 12 * FOUNDER.mean(), kind="numerical", what='FINDINGS["factor_mean"]')
    expect.close(f["factor_t"], nw_mean_t(FOUNDER.to_numpy()), kind="numerical", what='FINDINGS["factor_t"]')
    for k in ("alpha", "alpha_t", "alpha_low", "alpha_high", "r2"):
        expect.close(f[k], SPAN[k], kind="numerical", what=f'FINDINGS["{k}"]')


@check("FINDINGS: the tilts it carries", concept="stat.coefficient_inference",
       feedback="The QUAL loading and its Newey-West t, and the SMB loading, from the same regression.")
def findings_loadings(s):
    f = s.findings(FIELDS)
    expect.close(f["qual_loading"], SPAN["betas"]["QUAL"], kind="numerical", what='FINDINGS["qual_loading"]')
    expect.close(f["qual_t"], SPAN["betas_t"]["QUAL"], kind="numerical", what='FINDINGS["qual_t"]')
    expect.close(f["smb_loading"], SPAN["betas"]["SMB"], kind="numerical", what='FINDINGS["smb_loading"]')


@check("The verdict follows from the evidence", concept="stat.economic_significance",
       feedback="An alpha whose interval comfortably includes zero has not been shown to be new.")
def verdict(s):
    f = s.findings(FIELDS)
    expect.true(not f["is_new"], f'`FINDINGS["is_new"]`: the alpha\'s t is {SPAN["alpha_t"]:.2f} and its interval runs from '
                f'{SPAN["alpha_low"]:.3f} to {SPAN["alpha_high"]:.3f}.')


@check("report.md: findings and limitations, with the figures", concept="qr.factor_spanning",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the alpha, its t-statistic and the quality loading from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the alpha": SPAN["alpha"], "its t-statistic": SPAN["alpha_t"], "the quality loading": SPAN["betas"]["QUAL"]})


@check("Nothing passed in is changed", category="quality", concept="port.fama_french",
       feedback="Join and regress copies; never add the factor as a column of the caller's factors.")
def no_mutation(s):
    s.expect_no_mutation("spanning", FOUNDER.copy(), LIB[FIVE].copy())


@check("Hidden check", hidden=True, category="correctness", concept="qr.factor_spanning",
       feedback="A hidden check builds a factor from known exposures to three correlated simulated factors plus an alpha, "
       "with months missing from each: the regression must fit every factor together on the common months and report "
       "each coefficient under its own name, with the lags given.")
def simulated(s):
    rng = np.random.default_rng(20261218)
    idx = pd.date_range("2012-01-31", periods=120, freq="ME")
    F = pd.DataFrame(rng.normal(0, 0.03, (120, 3)), index=idx, columns=["value", "carry", "trend"])
    F["carry"] += 0.6 * F["value"]
    y = pd.Series(0.003 + 0.8 * F["value"] - 0.4 * F["carry"] + 0.2 * F["trend"] + rng.normal(0, 0.01, 120), index=idx)
    y.iloc[[3, 50]] = np.nan
    F = F.iloc[2:][["trend", "value", "carry"]]
    span(s, y, F, "a simulated factor, three simulated factors, lags=5", lags=5)


@check("Hidden check", hidden=True, category="edge", concept="qr.factor_spanning",
       feedback="A hidden check builds the factor from the plain founder score on a few months with the rows shuffled: "
       "breakpoints come from each date's rows only, and the size breakpoint uses every company that date, scored or not.")
def other_signal(s):
    part = PANEL[PANEL["date"].isin(pd.to_datetime(["2022-06-30", "2023-09-29", "2025-12-31"]))].sample(frac=1.0, random_state=12)
    factor(s, part, "score", 'three shuffled months, "score"')
