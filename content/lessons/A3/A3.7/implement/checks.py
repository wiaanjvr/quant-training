import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect, short


def returns_of(values, name="RVD", start="2026-03-02"):
    """A hand-made Series of daily returns on business days."""
    return pd.Series(values, index=pd.bdate_range(start, periods=len(values)), name=name, dtype="float64")


def feed_returns(ticker):
    feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
    closes = feed.pivot(index="date", columns="ticker", values="close")
    return (closes / closes.shift(1) - 1)[ticker]


def scored(s, name, returns, what, *args):
    """Call a function that must return a Series aligned with its input."""
    result = s.call(name, returns, *args)
    expect.true(
        isinstance(result, pd.Series),
        f"`{what}` should return a pandas Series, one value per date, but it returned {short(result)} "
        f"({type(result).__name__}).",
    )
    expect.true(
        result.index.equals(returns.index),
        f"`{what}` should keep the dates of the Series it was given, in the same order. Arithmetic on the whole "
        "Series does that by itself; sorting, dropping or resetting the index does not.",
    )
    return result


def expect_values(actual, expected, what, tol=1e-9):
    """Compare a Series with expected values, missing where expected is missing."""
    got = actual.to_numpy(dtype="float64")
    for position, (a, e) in enumerate(zip(got, expected)):
        label = f"{what} on {actual.index[position].date()}"
        if np.isnan(e):
            expect.true(np.isnan(a), f"`{label}` should be missing (NaN), because the return is missing, but it is {a!r}.")
        else:
            expect.close(float(a), float(e), tol=tol, what=label)


def as_float(value):
    """NumPy and pandas scalars as plain floats, so that messages read 0.02 rather than np.float64(0.02)."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return value


def reference_z(values):
    v = np.asarray(values, dtype=float)
    return (v - np.nanmean(v)) / np.nanstd(v, ddof=1)


def reference_mad(values):
    v = np.asarray(values, dtype=float)
    centre = np.nanmedian(v)
    return (v - centre) / (1.4826 * np.nanmedian(np.abs(v - centre)))


def reference_clip(values, lower, upper):
    v = np.asarray(values, dtype=float)
    low, high = np.nanquantile(v, lower), np.nanquantile(v, upper)
    return np.where(np.isnan(v), np.nan, np.minimum(np.maximum(v, low), high))


@check(
    "zscores: distance from the mean in standard deviations",
    concept="ds.outlier_rules",
    feedback="Subtract `returns.mean()` and divide by `returns.std()`. pandas' `std` divides by n - 1, which is "
    "what the specification asks for; NumPy's `np.std` divides by n unless you pass `ddof=1`.",
)
def z_by_hand(s):
    returns = returns_of([0.01, 0.02, 0.03, 0.04, 0.05])
    result = scored(s, "zscores", returns, "zscores(returns)")
    expect_values(result, reference_z(returns), "zscores(returns)")


@check(
    "Missing returns stay missing and play no part in the yardstick",
    category="edge",
    concept="ds.missing_data",
    feedback="A missing close means a missing return: keep it missing, and keep its date. pandas' `mean`, `std` "
    "and `median` skip NaN, and arithmetic with NaN gives NaN, so the whole-Series formula is already right. "
    "Filling missing values with 0 invents flat days and shrinks the spread; dropping them loses the dates.",
)
def missing_returns(s):
    values = [0.012, np.nan, -0.004, 0.021, np.nan, -0.017, 0.006, 0.150]
    returns = returns_of(values)
    expect_values(scored(s, "zscores", returns, "zscores(returns)"), reference_z(values), "zscores(returns)")
    expect_values(scored(s, "mad_scores", returns, "mad_scores(returns)"), reference_mad(values), "mad_scores(returns)")


@check(
    "mad_scores: distance from the median in robust standard deviations",
    concept="ds.robust_summaries",
    feedback="The centre is the median, not the mean. The spread is the median of the absolute differences from "
    "that median, multiplied by 1.4826 so that it reads like a standard deviation. Here the six returns have "
    "a median of 0.005 and a MAD of 0.02, so the return of 0.50 scores 0.495 / (1.4826 x 0.02), about 16.7.",
)
def mad_by_hand(s):
    values = [0.01, -0.02, 0.00, 0.03, -0.01, 0.50]
    result = scored(s, "mad_scores", returns_of(values), "mad_scores(returns)")
    expect_values(result, reference_mad(values), "mad_scores(returns)")


@check(
    "On SBT's year in the feed, the robust score sees the fall out of the bad price; the z-score does not",
    concept="ds.outlier_rules",
    feedback="This is the whole point of the robust score. The return of +9.34 into 677.90 inflates the standard "
    "deviation to about 0.60, so the z-score of the next day's -0.90 is only about -1.6. The median and the MAD "
    "barely move, so the robust score of that fall is about -61.",
)
def masking(s):
    sbt = feed_returns("SBT")
    z = scored(s, "zscores", sbt, 'zscores(returns["SBT"])')
    robust = scored(s, "mad_scores", sbt, 'mad_scores(returns["SBT"])')
    jump, fall = pd.Timestamp("2025-12-11"), pd.Timestamp("2025-12-12")
    expect.close(float(z[jump]), float(reference_z(sbt)[sbt.index.get_loc(jump)]), tol=0.05, what='zscores(returns["SBT"]) on 2025-12-11')
    expect.close(float(z[fall]), float(reference_z(sbt)[sbt.index.get_loc(fall)]), tol=0.02, what='zscores(returns["SBT"]) on 2025-12-12')
    expect.close(float(robust[jump]), float(reference_mad(sbt)[sbt.index.get_loc(jump)]), tol=0.5, what='mad_scores(returns["SBT"]) on 2025-12-11')
    expect.close(float(robust[fall]), float(reference_mad(sbt)[sbt.index.get_loc(fall)]), tol=0.05, what='mad_scores(returns["SBT"]) on 2025-12-12')


@check(
    "mad_scores refuses a series with no spread instead of dividing by zero",
    category="edge",
    concept="se.assertions",
    feedback="When more than half the returns are identical, as in a stale feed, the median absolute deviation is "
    "zero and every score would be infinite or NaN. Check `mad` before dividing and `raise ValueError(...)` with "
    "a message that says what was wrong: a sanity check that fails loudly.",
)
def no_spread(s):
    returns = returns_of([0.0, 0.0, 0.0, 0.012, 0.0, -0.02, 0.0])
    error = expect.raises(ValueError, s.fn("mad_scores"), returns, what="mad_scores(returns) on a stale series")
    expect.true(str(error).strip() != "", "The ValueError should carry a message saying why the series was refused.")


@check(
    "winsorise: values beyond the quantiles are pulled in to them",
    concept="ds.winsorisation",
    feedback="Compute `returns.quantile(lower)` and `returns.quantile(upper)` and pass them to "
    "`returns.clip(lower=..., upper=...)`. Winsorising replaces the extremes; it does not drop them, so the "
    "result has exactly as many values as the input. Here the quantiles fall between two values, and pandas "
    "interpolates between them.",
)
def winsorise_by_hand(s):
    values = [-0.30, -0.02, -0.01, 0.0, 0.005, 0.01, 0.012, 0.02, 0.03, 0.04, 0.60]
    returns = returns_of(values)
    result = scored(s, "winsorise", returns, "winsorise(returns, 0.05, 0.95)", 0.05, 0.95)
    expect_values(result, reference_clip(values, 0.05, 0.95), "winsorise(returns, 0.05, 0.95)")


@check(
    "winsorise: the default quantiles, with missing returns left missing",
    category="edge",
    concept="ds.missing_data",
    feedback="The defaults are `lower=0.01` and `upper=0.99`. `quantile` ignores missing values and `clip` leaves "
    "them as they are; filling them, or dropping them, changes what the Series says about the days the feed "
    "had no price.",
)
def winsorise_defaults(s):
    sbt = feed_returns("SBT")
    result = scored(s, "winsorise", sbt, 'winsorise(returns["SBT"])')
    expect_values(result, reference_clip(sbt, 0.01, 0.99), 'winsorise(returns["SBT"])', tol=1e-12)


@check(
    "trimmed_mean: int(proportion * n) values discarded from each end",
    concept="ds.robust_summaries",
    feedback="Sort the non-missing values, work out `k = int(proportion * n)`, and average `values[k:n - k]`. "
    "With ten values and a proportion of 0.1, one value goes from each end: here the -0.40 and the 0.90.",
)
def trimmed_by_hand(s):
    values = returns_of([0.05, -0.02, 0.01, 0.00, 0.03, -0.01, 0.02, 0.90, -0.40, 0.04])
    expect.close(as_float(s.call("trimmed_mean", values, 0.1)), 0.015, tol=1e-12, what="trimmed_mean(returns, 0.1)")
    sbt = feed_returns("SBT")
    ordered = np.sort(sbt.dropna().to_numpy())
    k = int(0.05 * len(ordered))
    expected = float(ordered[k:len(ordered) - k].mean())
    expect.close(as_float(s.call("trimmed_mean", sbt)), expected, tol=1e-12, what='trimmed_mean(returns["SBT"])')


@check(
    "trimmed_mean: a proportion that trims nothing gives the ordinary mean, and missing values are ignored",
    category="edge",
    concept="ds.numpy_aggregation",
    feedback="When `k` is 0, `values[k:-k]` is `values[0:0]`, which is empty, and its mean is NaN. Slice up to "
    "`n - k` instead. Missing values must be dropped before counting `n`, or they count as values and NaN "
    "poisons the mean.",
)
def trimmed_edges(s):
    three = returns_of([0.01, 0.02, 0.06])
    expect.close(as_float(s.call("trimmed_mean", three, 0.0)), 0.03, tol=1e-12, what="trimmed_mean([0.01, 0.02, 0.06], 0.0)")
    ten = returns_of([0.01, 0.02, 0.06, -0.01, 0.0, 0.03, 0.02, -0.02, 0.04, 0.05])
    expect.close(as_float(s.call("trimmed_mean", ten, 0.05)), 0.02, tol=1e-12, what="trimmed_mean(ten_returns, 0.05)")
    gaps = returns_of([0.01, np.nan, 0.02, -0.5, 0.03, np.nan, 0.04, 0.5, 0.02, 0.01, 0.0, 0.03])
    expect.close(
        as_float(s.call("trimmed_mean", gaps, 0.1)), 0.02, tol=1e-12, what="trimmed_mean(returns_with_two_missing, 0.1)"
    )


@check(
    "No function changes the Series it is given",
    category="quality",
    concept="ds.winsorisation",
    feedback="The caller's returns are evidence. `returns[returns > high] = high` writes into the caller's "
    "Series; `returns.clip(...)` and plain arithmetic build a new one.",
)
def untouched(s):
    for name, args in [("zscores", ()), ("mad_scores", ()), ("winsorise", (0.1, 0.9)), ("trimmed_mean", (0.1,))]:
        returns = returns_of([0.01, np.nan, -0.02, 0.4, 0.0, 0.03, -0.35, 0.02, 0.01, -0.01])
        before = returns.copy()
        try:
            s.fn(name)(returns, *args)
        except Exception as exc:  # noqa: BLE001
            raise CheckFailed(f"`{name}(returns)` raised {type(exc).__name__}: {exc}") from None
        expect.true(
            returns.equals(before),
            f"`{name}` changed the Series it was given. Build and return a new Series instead.",
        )
