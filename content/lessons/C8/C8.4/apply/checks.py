import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
PANEL = PANEL.assign(size=np.log(PANEL["mcap"]), value=np.log(PANEL["bm"]), quality=PANEL["roe"])
CONTROLS = ["size", "value", "quality"]
FIELDS = {"signal_ic": "number", "signal_ic_nw_t": "number", "neutral_ic": "number", "neutral_ic_nw_t": "number",
          "neutral_months": "number", "neutral_spread": "number", "neutral_spread_t": "number", "fm_signal": "number", "fm_signal_nw_t": "number", "fm_size_nw_t": "number",
          "fm_value_nw_t": "number", "fm_quality_nw_t": "number", "beyond_known_tilts": "bool", "explanation": "text"}


def z(x):
    lo, hi = np.percentile(x, [1, 99])
    w = np.clip(np.asarray(x, float), lo, hi)
    return (w - w.mean()) / w.std(ddof=1)


def ref_neutralise(frame, column, controls):
    out = pd.Series(np.nan, index=frame.index)
    ok = frame[[column] + list(controls)].notna().all(axis=1)
    for _, day in frame[ok].groupby("date"):
        if len(day) < 50:
            continue
        X = np.column_stack([np.ones(len(day))] + [z(day[c]) for c in controls])
        y = day[column].to_numpy(float)
        out.loc[day.index] = y - X @ np.linalg.solve(X.T @ X, X.T @ y)
    return out


def nw_t(x, lags=3):
    x = np.asarray(x, float)
    n, e = len(x), x - x.mean()
    s = sum((1 - abs(i - j) / (lags + 1)) * e[i] * e[j] for i in range(n) for j in range(max(0, i - lags), min(n, i + lags + 1)))
    return x.mean() / np.sqrt(s / n ** 2)


def ref_fm(frame, y, xs, lags=3):
    ok = frame[[y] + list(xs)].notna().all(axis=1)
    rows = []
    for _, day in frame[ok].groupby("date"):
        if len(day) < 50:
            continue
        X = np.column_stack([np.ones(len(day))] + [day[c].to_numpy(float) for c in xs])
        rows.append(np.linalg.solve(X.T @ X, X.T @ day[y].to_numpy(float)))
    c = np.array(rows)
    return pd.DataFrame({"coef": c.mean(axis=0), "t": c.mean(axis=0) / c.std(axis=0, ddof=1) * np.sqrt(len(c)),
                         "nw_t": [nw_t(c[:, k], lags) for k in range(c.shape[1])], "months": len(c)},
                        index=["const"] + list(xs))


def ic(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()]
    return pd.Series({k: np.corrcoef(g[column].rank(), g["next_return"].rank())[0, 1] for k, g in d.groupby("date") if len(g) >= 2})


RAW_IC = ic(PANEL, "signal")
NEUTRAL = PANEL.assign(neutral=ref_neutralise(PANEL, "signal", CONTROLS))
NEUTRAL_IC = ic(NEUTRAL, "neutral")
_q = NEUTRAL[NEUTRAL["neutral"].notna() & NEUTRAL["next_return"].notna()].copy()
_q["q"] = _q.groupby("date")["neutral"].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
_legs = _q.groupby(["date", "q"])["next_return"].mean().unstack()
NEUTRAL_SPREAD = _legs[5] - _legs[1]
FM_ROWS = PANEL.dropna(subset=["signal", "next_return"] + CONTROLS).copy()
for _c in CONTROLS:
    FM_ROWS[f"z_{_c}"] = FM_ROWS.groupby("date")[_c].transform(lambda x: pd.Series(z(x), index=x.index))
FM = ref_fm(FM_ROWS, "next_return", ["signal", "z_size", "z_value", "z_quality"])


def residuals(s, frame, column, controls, label):
    got = s.call("neutralise", frame, column, controls)
    expect.true(isinstance(got, pd.Series) and list(got.index) == list(frame.index),
                f"`neutralise({label})` should return a Series with the frame's index; it returned {short(got)}.")
    ref = ref_neutralise(frame, column, controls)
    a, b = got.to_numpy(float), ref.to_numpy(float)
    expect.true(np.array_equal(np.isnan(a), np.isnan(b)), f"`neutralise({label})` has residuals where the definition has "
                "none, or the reverse: only rows with the column and every control, on dates with at least 50 such rows.")
    bad = ~np.isclose(a, b, rtol=1e-7, atol=1e-10, equal_nan=True)
    expect.true(not bad.any(), f"`neutralise({label})` differs from the regression's residuals on {int(bad.sum())} row(s).")


def table(s, frame, y, xs, label, **kwargs):
    got = s.call("fama_macbeth", frame, y, xs, **kwargs)
    expect.true(isinstance(got, pd.DataFrame) and list(got.index) == ["const"] + list(xs),
                f"`fama_macbeth({label})` should return a DataFrame indexed by 'const' and then {list(xs)}; it returned {short(got)}.")
    ref = ref_fm(frame, y, xs, **kwargs)
    for name in ref.index:
        for col in ("coef", "t", "nw_t", "months"):
            expect.close(got.loc[name, col], ref.loc[name, col], kind="numerical", what=f"fama_macbeth({label}).loc[{name!r}, {col!r}]")


@check("neutralise: the signal against size, value and quality", concept="qr.fama_macbeth",
       feedback="On each date with at least 50 complete rows: z-score each control (winsorised at 1% and 99%, ddof=1) among "
       "those rows, regress the column on an intercept and the z-scores, keep the residuals at those rows.")
def neutral(s):
    residuals(s, PANEL, "signal", CONTROLS, 'panel, "signal", ["size", "value", "quality"]')


@check("fama_macbeth: next month's returns on the signal and the controls", concept="qr.fama_macbeth",
       feedback="On each date with at least 50 complete rows, OLS of y on an intercept and xs as given; then the mean of each "
       "coefficient over months, its classical t (ddof=1) and its Newey-West t.")
def fm(s):
    table(s, FM_ROWS, "next_return", ["signal", "z_size", "z_value", "z_quality"], 'rows, "next_return", [signal and the z-scores]')


@check("FINDINGS: the IC before and after", concept="qr.information_coefficient",
       feedback="The one-month IC of `signal` and of its neutralised residual, each with its mean and Newey-West t (3 lags), "
       "and the number of months the neutralised IC has.")
def findings_ic(s):
    f = s.findings(FIELDS)
    expect.close(f["signal_ic"], RAW_IC.mean(), kind="numerical", what='FINDINGS["signal_ic"]')
    expect.close(f["signal_ic_nw_t"], nw_t(RAW_IC.to_numpy()), kind="numerical", what='FINDINGS["signal_ic_nw_t"]')
    expect.close(f["neutral_ic"], NEUTRAL_IC.mean(), kind="numerical", what='FINDINGS["neutral_ic"]')
    expect.close(f["neutral_ic_nw_t"], nw_t(NEUTRAL_IC.to_numpy()), kind="numerical", what='FINDINGS["neutral_ic_nw_t"]')
    expect.equal(int(f["neutral_months"]), len(NEUTRAL_IC), what='FINDINGS["neutral_months"]')


@check("FINDINGS: the quintile spread of what is left", concept="qr.quantile_portfolios",
       feedback="C8.3's sort on the neutralised signal: rank with method=\"first\" in the panel's order, qcut into five each "
       "month, equal-weighted, top minus bottom; the mean times 12 and its classical t.")
def findings_spread(s):
    f = s.findings(FIELDS)
    expect.close(f["neutral_spread"], 12 * NEUTRAL_SPREAD.mean(), rel=5e-3, what='FINDINGS["neutral_spread"]')
    expect.close(f["neutral_spread_t"], NEUTRAL_SPREAD.mean() / NEUTRAL_SPREAD.std(ddof=1) * np.sqrt(len(NEUTRAL_SPREAD)),
                 rel=5e-3, what='FINDINGS["neutral_spread_t"]')


@check("FINDINGS: what earns a premium with everything in the regression", concept="stat.coefficient_inference",
       feedback="Regress next_return on signal and the three z-scored controls (z-scores per date among rows with all of "
       "them); report the signal's mean coefficient and every Newey-West t.")
def findings_fm(s):
    f = s.findings(FIELDS)
    expect.close(f["fm_signal"], FM.loc["signal", "coef"], kind="numerical", what='FINDINGS["fm_signal"]')
    for key, name in (("fm_signal_nw_t", "signal"), ("fm_size_nw_t", "z_size"), ("fm_value_nw_t", "z_value"), ("fm_quality_nw_t", "z_quality")):
        expect.close(f[key], FM.loc[name, "nw_t"], kind="numerical", what=f'FINDINGS["{key}"]')


@check("The conclusion follows from the evidence", concept="qr.alpha_sources",
       feedback="With the tilts held fixed, compare the founder signal's t-statistics with any reasonable hurdle.")
def conclusion(s):
    f = s.findings(FIELDS)
    expect.true(not f["beyond_known_tilts"], f'`FINDINGS["beyond_known_tilts"]`: the neutralised IC has a t of '
                f'{nw_t(NEUTRAL_IC.to_numpy()):.2f} and the Fama-MacBeth coefficient {FM.loc["signal", "nw_t"]:.2f}.')


@check("report.md: findings and limitations, with the figures", concept="stat.economic_significance",
       feedback="Your code must write report.md with sections headed Findings and Limitations (30 words each at least), "
       "stating the signal's IC, the neutralised IC and its t from the computed values.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the signal's IC": RAW_IC.mean(), "the neutralised IC": NEUTRAL_IC.mean(),
                               "its t": nw_t(NEUTRAL_IC.to_numpy())})


@check("Nothing passed in is changed", category="quality", concept="qr.fama_macbeth",
       feedback="Compute z-scores and residuals in new arrays; never add columns to the caller's frame.")
def no_mutation(s):
    part = PANEL[PANEL["date"] >= "2025-01-31"].copy()
    s.expect_no_mutation("neutralise", part, "signal", CONTROLS)


def simulated(seed, months=30, n=120):
    """A cross-section where returns load on two characteristics with known premia; shuffled rows; a small month."""
    rng = np.random.default_rng(seed)
    rows = []
    for k, d in enumerate(pd.date_range("2018-01-31", periods=months, freq="ME")):
        m = 40 if k == 3 else n
        a, b = rng.normal(size=m), rng.lognormal(0, 0.8, m)
        sig = 0.5 * a + rng.normal(size=m)
        r = 0.002 + 0.004 * a + 0.001 * np.log(b) + rng.normal(0, 0.03, m)
        rows.append(pd.DataFrame({"date": d, "sig": sig, "a": a, "b": b, "ret": r}))
    frame = pd.concat(rows, ignore_index=True)
    frame.loc[rng.choice(len(frame), 30, replace=False), "b"] = np.nan
    frame = frame.sample(frac=1.0, random_state=seed)
    frame.index = rng.permutation(len(frame)) + 7000
    return frame


@check("Hidden check", hidden=True, category="correctness", concept="qr.fama_macbeth",
       feedback="A hidden check uses a simulated cross-section with known premia, missing values, shuffled rows and a month "
       "with too few companies: the controls and the dependent variable are arguments, and a month needs 50 complete rows.")
def simulated_fm(s):
    frame = simulated(20261217)
    table(s, frame, "ret", ["a", "b"], 'a simulated frame, "ret", ["a", "b"]', lags=2)
    residuals(s, frame, "sig", ["a", "b"], 'a simulated frame, "sig", ["a", "b"]')
