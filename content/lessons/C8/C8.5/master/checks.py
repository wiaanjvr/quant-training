import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

PAIR = pd.read_csv("adviser_pair.csv", parse_dates=["date"]).set_index("date")
FIELDS = {"r2_levels": "number", "slope_t_levels": "number", "r2_returns": "number", "residual_autocorrelation": "number",
          "df_t_wyvern": "number", "df_t_glenarm": "number", "eg_t": "number", "cointegrated": "bool",
          "rolling_r2_min": "number", "rolling_r2_max": "number", "trade_supported": "bool", "explanation": "text"}
KEYS = ["r2_levels", "slope_t_levels", "r2_returns", "residual_autocorrelation", "df_t_a", "df_t_b", "eg_t", "cointegrated"]


def simple_fit(x, y):
    """One regressor with an intercept, in closed form: slope, its classical t, residuals, R-squared."""
    xc, yc = x - x.mean(), y - y.mean()
    slope = (xc @ yc) / (xc @ xc)
    resid = yc - slope * xc
    se = math.sqrt(resid @ resid / (len(y) - 2) / (xc @ xc))
    return slope, slope / se, resid, 1 - (resid @ resid) / (yc @ yc)


def reference(a, b):
    d = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna().sort_index()
    la, lb = np.log(d["a"].to_numpy()), np.log(d["b"].to_numpy())
    _, t_levels, u, r2_levels = simple_fit(lb, la)
    r2_returns = simple_fit(np.diff(lb), np.diff(la))[3]
    acf1 = float(np.sum(u[1:] * u[:-1]) / np.sum(u * u))      # u already has mean zero
    df_a, df_b = simple_fit(la[:-1], np.diff(la))[1], simple_fit(lb[:-1], np.diff(lb))[1]
    gamma = (u[:-1] @ np.diff(u)) / (u[:-1] @ u[:-1])
    rss = np.sum((np.diff(u) - gamma * u[:-1]) ** 2)
    eg_t = gamma / math.sqrt(rss / (len(u) - 2) / (u[:-1] @ u[:-1]))
    return dict(r2_levels=r2_levels, slope_t_levels=t_levels, r2_returns=r2_returns, residual_autocorrelation=acf1,
                df_t_a=df_a, df_t_b=df_b, eg_t=eg_t, cointegrated=bool(eg_t < -3.34))


def reference_rolling(a, b, window):
    d = pd.concat([a.rename("a"), b.rename("b")], axis=1).dropna().sort_index()
    la, lb = np.log(d["a"].to_numpy()), np.log(d["b"].to_numpy())
    return pd.Series({d.index[end - 1]: simple_fit(lb[end - window:end], la[end - window:end])[3]
                      for end in range(window, len(d) + 1)})


REF = reference(PAIR["WYVN"], PAIR["GLNM"])
ROLL = reference_rolling(PAIR["WYVN"], PAIR["GLNM"], 250)


def cointegrated_pair(seed, n=600):
    """A holding company and its main asset: the log gap is AR(1) with phi 0.9 around 0.8 times the asset."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-03-01", periods=n)
    x = np.log(30) + np.cumsum(rng.normal(0.0002, 0.014, n))
    gap = np.zeros(n)
    for t in range(1, n):
        gap[t] = 0.9 * gap[t - 1] + rng.normal(0, 0.007)
    y = 0.8 * x + gap + 0.3
    return pd.Series(np.exp(y), index=dates), pd.Series(np.exp(x), index=dates)


def diagnostics(s, a, b, label):
    got = s.call("pair_diagnostics", a, b)
    expect.true(isinstance(got, dict) and set(KEYS) <= set(got),
                f"`pair_diagnostics({label})` should return a dict with the keys {', '.join(KEYS)}, but it returned {short(got)}.")
    return got


def agree(s, a, b, label):
    got, ref = diagnostics(s, a, b, label), reference(a, b)
    for key in KEYS[:-1]:
        expect.close(got[key], ref[key], kind="numerical", what=f'pair_diagnostics({label})["{key}"]')
    expect.equal(bool(got["cointegrated"]), ref["cointegrated"], what=f'pair_diagnostics({label})["cointegrated"]')


def agree_rolling(s, a, b, window, label):
    got, ref = s.call("rolling_r2", a, b, window), reference_rolling(a, b, window)
    expect.true(isinstance(got, pd.Series), f"`rolling_r2({label})` should return a Series indexed by date, but it returned {short(got)}.")
    expect.equal(len(got), len(ref), what=f"len(rolling_r2({label}))")
    expect.equal(pd.Timestamp(got.index[0]), ref.index[0], what=f"rolling_r2({label}).index[0]")
    for day in (ref.index[0], ref.index[len(ref) // 3], ref.index[-1]):
        expect.close(got.loc[day], ref.loc[day], kind="numerical", what=f"rolling_r2({label})[{day.date()}]")


@check("FINDINGS: the levels regression and its residuals", concept="stat.spurious_correlation",
       feedback="Regress log Wyvern on log Glenarm with an intercept: R-squared, the slope's classical t, and the lag-1 "
       "autocorrelation of the residuals (cross-products about the mean over the sum of squares).")
def findings_levels(s):
    found = s.findings(FIELDS)
    for key in ("r2_levels", "slope_t_levels", "residual_autocorrelation"):
        expect.close(found[key], REF[key], kind="numerical", what=f'FINDINGS["{key}"]')


@check("FINDINGS: returns, unit roots and cointegration", concept="qr.stationarity_intro",
       feedback="Returns are differences of the log prices; each Dickey-Fuller regression has a constant; the Engle-Granger "
       "step regresses the change of the levels residual on its previous value without a constant.")
def findings_tests(s):
    found = s.findings(FIELDS)
    for key, ref_key in (("r2_returns", "r2_returns"), ("df_t_wyvern", "df_t_a"), ("df_t_glenarm", "df_t_b"), ("eg_t", "eg_t")):
        expect.close(found[key], REF[ref_key], kind="numerical", what=f'FINDINGS["{key}"]')
    expect.true(not found["cointegrated"], f'`FINDINGS["cointegrated"]`: the Engle-Granger t is {REF["eg_t"]:.2f}, above -3.34.')


@check("FINDINGS: the rolling R-squared and the verdict", concept="qr.rolling_estimation",
       feedback="The lowest and highest R-squared of log levels over 250 common dates ending on each date. The verdict must "
       "follow from the tests: a levels relationship needs the gap to come back.")
def findings_verdict(s):
    found = s.findings(FIELDS)
    expect.close(found["rolling_r2_min"], ROLL.min(), kind="numerical", what='FINDINGS["rolling_r2_min"]')
    expect.close(found["rolling_r2_max"], ROLL.max(), kind="numerical", what='FINDINGS["rolling_r2_max"]')
    expect.true(not found["trade_supported"], '`FINDINGS["trade_supported"]`: the pair is not cointegrated and the daily '
                f'returns share an R-squared of {REF["r2_returns"]:.4f}. What in the data would pull Wyvern back to the line?')


@check("pair_diagnostics on the adviser's pair", concept="stat.spurious_correlation",
       feedback="Every figure on the aligned log prices, with classical standard errors; `cointegrated` is a bool.")
def function_on_pair(s):
    agree(s, PAIR["WYVN"], PAIR["GLNM"], 'pair["WYVN"], pair["GLNM"]')


@check("rolling_r2 on the adviser's pair", concept="qr.rolling_estimation",
       feedback="For each common date from the window-th on, the R-squared of log Wyvern on log Glenarm over the window "
       "dates ending on that date, dated by that date: a trailing window, never a centred one.")
def rolling_on_pair(s):
    agree_rolling(s, PAIR["WYVN"], PAIR["GLNM"], 250, 'pair["WYVN"], pair["GLNM"], 250')


@check("report.md: findings and limitations, with the figures", concept="qr.stationarity_intro",
       feedback="Your code must write report.md with sections headed Findings and Limitations (at least 30 words each), "
       "stating the R-squared of levels and of returns, the Engle-Granger t, and the lowest and highest 250-day rolling "
       "R-squared, each written from the computed value.")
def report(s):
    s.report(["Findings", "Limitations"])
    s.expect_figures_reported({"the R-squared of levels": REF["r2_levels"], "the R-squared of returns": REF["r2_returns"],
                               "the Engle-Granger t": REF["eg_t"], "the lowest rolling R-squared": ROLL.min(),
                               "the highest rolling R-squared": ROLL.max()})


@check("Nothing passed in is changed", category="quality", concept="ds.pandas_rolling",
       feedback="Align into a new table; never sort, log or fill the caller's Series in place.")
def no_mutation(s):
    s.expect_no_mutation("pair_diagnostics", PAIR["WYVN"].copy(), PAIR["GLNM"].copy())
    s.expect_no_mutation("rolling_r2", PAIR["WYVN"].copy(), PAIR["GLNM"].copy(), 250)


@check("Hidden check", hidden=True, category="correctness", concept="qr.stationarity_intro",
       feedback="A hidden check gives a pair your function has never seen, whose prices really are tied together, on dates "
       "that do not match. Every figure must come from the dates both series have, and the Engle-Granger step must have no "
       "constant: the verdict has to follow the residuals, not the R-squared.")
def unseen_cointegrated(s):
    y, x = cointegrated_pair(20261217)
    agree(s, y.iloc[11:], x.iloc[:-6], "a pair it has never seen")


@check("Hidden check", hidden=True, category="edge", concept="qr.rolling_estimation",
       feedback="A hidden check passes two series with gaps and different start dates and another window. The rolling "
       "R-squared must be computed over exactly the window common dates ending on each date, dated by that date, using "
       "nothing later.")
def rolling_unseen(s):
    y, x = cointegrated_pair(20261218, n=300)
    y = y.copy()
    y.iloc[[50, 51, 120]] = np.nan
    agree_rolling(s, y.iloc[4:], x, 60, "a pair with gaps, 60")
    s.expect_no_lookahead("rolling_r2", y.iloc[4:], x, 60)


@check("Hidden check", hidden=True, category="edge", concept="stat.spurious_correlation",
       feedback="A hidden check gives two unrelated random walks with gaps in one of them. Keep only the dates both series "
       "have before taking logs, returns or residuals; returns then run from one common date to the next.")
def unseen_spurious(s):
    rng = np.random.default_rng(20261219)
    dates = pd.bdate_range("2020-06-01", periods=500)
    a = pd.Series(np.exp(3 + np.cumsum(rng.normal(0.001, 0.015, 500))), index=dates)
    b = pd.Series(np.exp(4 + np.cumsum(rng.normal(0.001, 0.012, 500))), index=dates)
    a.iloc[[10, 200, 201, 333]] = np.nan
    agree(s, a, b, "two unrelated walks, one with gaps")
