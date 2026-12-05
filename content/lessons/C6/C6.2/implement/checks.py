import numpy as np
import pandas as pd

from qcheck import check, expect, short

VALUES = pd.read_csv("model_values.csv", parse_dates=["date"]).set_index("date")
COLUMNS = ["peak", "trough", "recovery", "depth", "decline", "recovery_days", "duration", "ongoing"]


def ref_episodes(values):
    """Independent: running peak by a loop, episodes from the positions where the value is at its running peak."""
    v = values.dropna()
    x, dates = v.to_numpy(dtype=float), v.index
    peak_value, dd = -np.inf, []
    for value in x:
        peak_value = max(peak_value, value)
        dd.append(value / peak_value - 1)
    dd = np.array(dd)
    at_peak = np.flatnonzero(dd == 0)
    rows = []
    for k, p in enumerate(at_peak):
        nxt = at_peak[k + 1] if k + 1 < len(at_peak) else None
        end = nxt if nxt is not None else len(x)
        if end - p <= 1:
            continue
        seg = dd[p + 1:end]
        trough = p + 1 + int(np.argmin(seg))
        rows.append((dates[p], dates[trough], dates[nxt] if nxt is not None else pd.NaT, float(dd[trough]), trough - p,
                     float(nxt - trough) if nxt is not None else np.nan, (nxt if nxt is not None else len(x) - 1) - p,
                     nxt is None))
    return rows, dd


def series(n, start="2025-01-01"):
    return pd.bdate_range(start, periods=n)


def episodes(s, values, label):
    got = s.call("drawdown_episodes", values)
    expect.true(isinstance(got, pd.DataFrame) and all(c in got.columns for c in COLUMNS),
                f"`drawdown_episodes({label})` should return a DataFrame with the columns {', '.join(COLUMNS)}; it returned "
                f"{short(got)}.")
    return got


def agrees(got, values, label):
    rows, _ = ref_episodes(values)
    expect.true(len(got) == len(rows), f"`drawdown_episodes({label})` should have {len(rows)} episodes; it has {len(got)}.")
    for k, ref in enumerate(rows):
        row = got.iloc[k]
        for c, e in zip(COLUMNS, ref):
            a = row[c]
            what = f"drawdown_episodes({label}).iloc[{k}]['{c}']"
            if c in ("peak", "trough", "recovery"):
                expect.true((pd.isna(a) and pd.isna(e)) or (not pd.isna(a) and pd.Timestamp(a) == e),
                            f"`{what}` should be {e if not pd.isna(e) else 'NaT'}, but it is {a}.")
            elif c == "depth":
                expect.close(float(a), e, rel=1e-12, tol=1e-15, what=what)
            elif c == "recovery_days":
                expect.true((pd.isna(a) and np.isnan(e)) or (not pd.isna(a) and float(a) == e),
                            f"`{what}` should be {'NaN (still under water)' if np.isnan(e) else int(e)}, but it is {a}.")
            elif c == "ongoing":
                expect.equal(bool(a), e, what=what)
            else:
                expect.true(not pd.isna(a), f"`{what}` should be {int(e)} (rows), but it is missing. An episode still under "
                            "water still has a decline and a duration so far.")
                expect.equal(int(a), int(e), what=what)


@check("Growth's drawdown series and maximum drawdown", concept="risk.max_drawdown",
       feedback="Divide each value by the highest value up to and including that date (the running peak), not by the "
       "overall maximum, and subtract one. The maximum drawdown is the most negative of these.")
def growth_series(s):
    _, dd = ref_episodes(VALUES["growth"])
    got = s.call("drawdown_series", VALUES["growth"])
    expect.true(isinstance(got, pd.Series) and len(got) == len(dd),
                f"`drawdown_series(values['growth'])` should return a Series with one value per date; it returned {short(got)}.")
    expect.seq_close(list(np.asarray(got, dtype=float)), list(dd), tol=1e-12, what="drawdown_series(values['growth'])")
    for model in VALUES.columns:
        expect.close(s.call("max_drawdown", VALUES[model]), float(ref_episodes(VALUES[model])[1].min()), rel=1e-12,
                     what=f"max_drawdown(values['{model}'])")


@check("Every episode of the Growth model", concept="risk.max_drawdown",
       feedback="One row per run of dates under water: the peak is the last date at the peak before the run, the trough the "
       "first date of the lowest drawdown, the recovery the first date back at or above the peak; durations count rows.")
def growth_episodes(s):
    agrees(episodes(s, VALUES["growth"], "values['growth']"), VALUES["growth"], "values['growth']")


@check("A late launch and an ongoing episode", category="edge", concept="risk.max_drawdown",
       feedback="Drop the missing values before the launch; an episode still under water at the end has no recovery (NaT), "
       "recovery_days NaN, duration = last date - peak, and ongoing True.")
def income(s):
    agrees(episodes(s, VALUES["income"], "values['income']"), VALUES["income"], "values['income']")


@check("Back exactly at the peak ends an episode; a first-day fall is an episode", category="edge",
       concept="fin.drawdown",
       feedback="A value equal to its running peak has a drawdown of exactly 0: the episode is over. The first value is the "
       "first peak, so a fall on the next day starts an episode whose peak is the first date.")
def ties(s):
    v = pd.Series([100.0, 95.0, 100.0, 97.0, 101.0, 99.0], index=series(6))
    agrees(episodes(s, v, "[100, 95, 100, 97, 101, 99]"), v, "[100, 95, 100, 97, 101, 99]")
    w = pd.Series([100.0, 98.0, 96.0, 96.0, 99.0, 100.5], index=series(6, "2025-03-03"))
    agrees(episodes(s, w, "[100, 98, 96, 96, 99, 100.5]"), w, "[100, 98, 96, 96, 99, 100.5]")


@check("A portfolio that never falls", category="edge", concept="risk.max_drawdown",
       feedback="With no day under water there are no episodes: an empty DataFrame with the same columns, and a maximum "
       "drawdown of 0.0.")
def never_falls(s):
    v = pd.Series([100.0, 100.0, 101.5, 102.0, 102.0, 103.1], index=series(6))
    got = episodes(s, v, "a series that only rises")
    expect.true(len(got) == 0, f"`drawdown_episodes(a series that only rises)` should be empty; it has {len(got)} rows.")
    expect.close(s.call("max_drawdown", v), 0.0, tol=0.0, what="max_drawdown(a series that only rises)")


@check("A market that never recovers", category="edge", concept="risk.max_drawdown",
       feedback="An alternative history of the index fell for most of three years: the series must work on any values, and "
       "its last episode is ongoing.")
def bear(s):
    m = pd.read_csv("bear_market.csv", parse_dates=["date"]).set_index("date")["index"]
    agrees(episodes(s, m, "bear_index"), m, "bear_index")


@check("A million values, fast; nothing changed", category="efficiency", concept="ds.numpy_vectorisation",
       feedback="Use the vectorised running maximum (cummax or np.maximum.accumulate) rather than a Python loop over the "
       "values, and work on new objects rather than the Series you were given.")
def fast(s):
    rng = np.random.default_rng(20261206)
    big = pd.Series(100 * np.cumprod(1 + rng.normal(0.0002, 0.01, 1_000_000)),
                    index=pd.date_range("2000-01-03", periods=1_000_000, freq="min"))
    seconds = s.seconds("drawdown_series", big)
    expect.true(seconds < 0.05, f"`drawdown_series` took {seconds:.3f} s on a million values; it should take well under a "
                "twentieth of a second (a vectorised running maximum takes a few milliseconds).")
    s.expect_no_mutation("drawdown_episodes", VALUES["income"].copy())
    s.expect_no_mutation("drawdown_series", VALUES["growth"].copy())
