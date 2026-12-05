import numpy as np
import pandas as pd

from qcheck import check, expect, short

PANEL = pd.read_parquet("signal_panel.parquet")
KEYS = ["mean", "sd", "icir", "t", "nw_t", "months"]


def ref_ic(frame, column, horizon=1):
    """Merge each formation date's signals with the panel shifted back by horizon - 1 dates; Pearson of ranks."""
    dates = sorted(frame["date"].unique())
    shift = {dates[k]: dates[k - horizon + 1] for k in range(horizon - 1, len(dates))}
    later = frame[["date", "company_id", "next_return"]].copy()
    later["date"] = later["date"].map(shift)
    later = later.dropna(subset=["date"])
    pairs = frame[["date", "company_id", column]].dropna().merge(later, on=["date", "company_id"]).dropna()
    out = {}
    for d, g in pairs.groupby("date"):
        if len(g) >= 2:
            out[d] = np.corrcoef(g[column].rank(), g["next_return"].rank())[0, 1]
    return pd.Series(out).sort_index()


def ref_summary(ic, lags=3):
    """Newey-West as a sandwich for a regression on a constant, by a double loop."""
    x = pd.Series(ic).dropna().to_numpy(float)
    n, e = len(x), x - x.mean()
    s = sum((1 - abs(i - j) / (lags + 1)) * e[i] * e[j] for i in range(n) for j in range(max(0, i - lags), min(n, i + lags + 1)))
    sd = x.std(ddof=1)
    return {"mean": x.mean(), "sd": sd, "icir": x.mean() / sd, "t": x.mean() / sd * np.sqrt(n), "nw_t": x.mean() / np.sqrt(s / n ** 2), "months": n}


def series(s, frame, column, label, **kwargs):
    got = s.call("ic_series", frame, column, **kwargs)
    expect.true(isinstance(got, pd.Series), f"`ic_series({label})` should return a Series, but it returned {short(got)}.")
    return got


def agree(s, frame, column, label, horizon=1):
    got, ref = series(s, frame, column, label, horizon=horizon), ref_ic(frame, column, horizon)
    expect.equal(len(got), len(ref), what=f"len(ic_series({label}))")
    expect.true(list(pd.DatetimeIndex(got.index)) == list(ref.index), f"`ic_series({label})` should be indexed by formation date, in order.")
    bad = ~np.isclose(got.to_numpy(float), ref.to_numpy(float), rtol=1e-9, atol=1e-12)
    expect.true(not bad.any(), f"`ic_series({label})` differs on {int(bad.sum())} date(s), the first "
                f"{pd.Timestamp(ref.index[int(np.argmax(bad))]).date() if bad.any() else ''}.")


def summary(s, ic, label, **kwargs):
    got = s.call("ic_summary", ic, **kwargs)
    expect.true(isinstance(got, dict) and all(k in got for k in KEYS), f"`ic_summary({label})` should return a dict with {KEYS}; it returned {short(got)}.")
    ref = ref_summary(ic, **kwargs)
    for k in KEYS:
        expect.close(got[k], ref[k], kind="numerical", what=f'ic_summary({label})["{k}"]')


SIGNAL_IC = ref_ic(PANEL, "signal")


@check("ic_series: Eleanor's signal, one month ahead", concept="qr.information_coefficient",
       feedback="On each formation date: the Spearman correlation between the signal and next_return across companies with both.")
def one_month(s):
    agree(s, PANEL, "signal", 'panel, "signal"')


@check("ic_series: longer horizons", concept="qr.signal_decay",
       feedback="For horizon h, each company's return is the next_return on its row h - 1 formation dates later; a company "
       "without that row is left out, and dates whose horizon runs past the last date are dropped.")
def horizons(s):
    agree(s, PANEL, "signal", 'panel, "signal", horizon=3', horizon=3)
    agree(s, PANEL, "signal", 'panel, "signal", horizon=12', horizon=12)


@check("ic_summary: the signal's ICs", concept="stat.coefficient_inference",
       feedback="mean, sd with ddof=1, ICIR = mean / sd, t = mean / (sd / sqrt(n)), the Newey-West t with 3 lags and Bartlett "
       "weights, no small-sample factor, and the number of months.")
def summary_signal(s):
    summary(s, SIGNAL_IC, "ic_series(panel, \"signal\")")


@check("ic_summary: the number of lags is an argument", category="edge", concept="stat.autocorrelated_errors",
       feedback="Use `lags` lags with weights 1 - l / (lags + 1); NaN values are dropped before anything is computed.")
def lags(s):
    rng = np.random.default_rng(20261216)
    x = np.zeros(80)
    for k in range(1, 80):
        x[k] = 0.6 * x[k - 1] + rng.normal(0.01, 0.04)
    ic = pd.Series(x, index=pd.date_range("2015-01-31", periods=80, freq="ME"))
    ic.iloc[[5, 40]] = np.nan
    summary(s, ic, "an autocorrelated series with two NaN, lags=6", lags=6)


@check("Nothing passed in is changed", category="quality", concept="qr.information_coefficient",
       feedback="Index and filter copies; never set the caller's index or add columns.")
def no_mutation(s):
    s.expect_no_mutation("ic_series", PANEL[PANEL["date"] >= "2025-06-30"].copy(), "signal", horizon=2)


@check("The figures are printed", concept="qr.signal_decay",
       feedback="Print the summary of `signal` at one month and its mean IC at horizons 1, 3, 6 and 12.")
def printed(s):
    out = s.stdout
    for h in (1, 3, 6, 12):
        v = ref_ic(PANEL, "signal", h).mean()
        expect.true(f"{v:.4f}" in out or f"{v:.3f}" in out, f"The output should state the mean IC at horizon {h}, {v:.4f}.")


def hand_built():
    """Three dates, unsorted rows; a company missing from the later dates; NaN signals and returns; a date with one company."""
    d = pd.to_datetime
    rows = [("2024-01-31", c, sig, r) for c, sig, r in ((1, 0.5, 0.02), (2, -0.3, -0.01), (3, 1.2, 0.04), (4, 0.1, np.nan), (5, np.nan, 0.03), (6, 0.8, -0.02))]
    rows += [("2024-02-29", c, sig, r) for c, sig, r in ((1, 0.4, 0.01), (2, -0.2, 0.03), (3, 1.0, -0.02), (5, 0.3, 0.05), (6, 0.9, 0.00))]
    rows += [("2024-03-28", c, sig, r) for c, sig, r in ((2, 0.7, 0.01), (3, -0.4, 0.02), (6, 0.2, -0.03))]
    rows += [("2024-04-30", 9, 1.0, 0.05)]
    frame = pd.DataFrame(rows, columns=["date", "company_id", "sig", "next_return"])
    frame["date"] = d(frame["date"])
    return frame.sample(frac=1.0, random_state=8).set_index(pd.Index(range(900, 900 + len(frame))))


@check("Hidden check", hidden=True, category="edge", concept="qr.signal_decay",
       feedback="A hidden check uses a few hand-built rows in shuffled order: companies that leave the panel before the "
       "horizon, missing signals and returns, and a date with a single company. Pairs need both values, a date needs two "
       "companies, and the later return belongs to the same company.")
def hand(s):
    frame = hand_built()
    agree(s, frame, "sig", "hand-built rows, \"sig\"")
    agree(s, frame, "sig", "hand-built rows, \"sig\", horizon=2", horizon=2)


@check("Hidden check", hidden=True, category="correctness", concept="qr.information_coefficient",
       feedback="A hidden check computes the plain founder score's ICs at two months: the column and the horizon are "
       "arguments.")
def score_two(s):
    agree(s, PANEL, "score", 'panel, "score", horizon=2', horizon=2)
