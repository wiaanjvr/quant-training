import numpy as np
import pandas as pd
from scipy import stats

from qcheck import CheckFailed, check, expect

TENORS = [1, 3, 6, 12, 24]
RATES = [0.0380, 0.0390, 0.0395, 0.0385, 0.0370]
_CACHE = {}


def valuations():
    """The workspace file as the brief says to read it, a fresh copy every time."""
    if "frame" not in _CACHE:
        _CACHE["frame"] = pd.read_csv("iyer_valuations.csv", parse_dates=["date"])
    return _CACHE["frame"].copy()


def reference_returns():
    """Independent route: plain arrays, no shift."""
    frame = valuations()
    value = frame["value"].to_numpy(dtype=float)
    flow = frame["flow"].to_numpy(dtype=float)
    return frame["date"].iloc[1:].to_numpy(), (value[1:] - flow[1:]) / value[:-1] - 1


def call(s, name, *args, what, **kwargs):
    """Call the player's function, describing the call as the player would type it."""
    try:
        return s.call(name, *args, **kwargs)
    except CheckFailed as failure:
        text = str(failure)
        if " raised " in text:
            raise CheckFailed(f"`{what}` raised " + text.split(" raised ", 1)[1], raised=failure.raised) from None
        raise


def as_series(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.Series):
        raise CheckFailed(f"`{what}` should return a pandas Series, but it returned a {type(value).__name__}.")
    return value


def as_profile(value, what):
    keys = ["mean", "std", "skew", "excess_kurtosis", "worst_day", "observed_tail", "normal_tail", "t_tail"]
    if not isinstance(value, dict):
        raise CheckFailed(f"`{what}` should return a dict, but it returned {type(value).__name__}.")
    if sorted(value) != sorted(keys):
        raise CheckFailed(f"`{what}` should have exactly the keys {keys}; it has {sorted(value)}.")
    return value


@check(
    "daily_returns: 779 returns indexed by date, starting the day after the first",
    concept="ds.numpy_vectorisation",
    feedback="The first day has no previous close to compare with, so the result starts on 7 November 2023. "
    "Index by the `date` column so that each return is labelled with its day.",
)
def returns_shape(s):
    got = as_series(call(s, "daily_returns", valuations(), what="daily_returns(valuations)"), "daily_returns(valuations)")
    expect.true(len(got) == 779, f"`daily_returns(valuations)` has {len(got)} values; it should have 779, one for every day after the first.")
    expect.true(
        isinstance(got.index, pd.DatetimeIndex),
        f"The index of `daily_returns(valuations)` should be a DatetimeIndex, but it is a {type(got.index).__name__}. "
        "Set the `date` column as the index.",
    )
    expect.true(
        got.index[0] == pd.Timestamp("2023-11-07") and got.index[-1] == pd.Timestamp("2026-10-30"),
        f"`daily_returns(valuations)` should run from 2023-11-07 to 2026-10-30, but runs from "
        f"{got.index[0]} to {got.index[-1]}.",
    )


@check(
    "daily_returns: each day's value, less its flow, against the previous close",
    concept="ds.numpy_vectorisation",
    feedback="The portfolio's return on a day is (value - flow) / previous value - 1. Using the closing value "
    "alone counts the family's own money as performance.",
)
def returns_values(s):
    dates, expected = reference_returns()
    got = as_series(call(s, "daily_returns", valuations(), what="daily_returns(valuations)"), "daily_returns(valuations)")
    expect.seq_close(got.to_numpy(dtype=float), list(expected), tol=1e-12, what="daily_returns(valuations)")


@check(
    "On the day of the 220,000 deposit the return is the portfolio's, not the deposit's",
    category="edge",
    concept="fin.money_weighted_return",
    feedback="On 4 September 2026 the family paid in 220,000 and the value jumped. A return that includes "
    "the deposit is about +11%; the portfolio itself moved far less. Remove the flow before dividing.",
)
def deposit_day(s):
    dates, expected = reference_returns()
    position = list(pd.to_datetime(dates)).index(pd.Timestamp("2026-09-04"))
    got = as_series(call(s, "daily_returns", valuations(), what="daily_returns(valuations)"), "daily_returns(valuations)")
    expect.close(float(got.loc["2026-09-04"]), float(expected[position]), tol=1e-12, what='daily_returns(valuations).loc["2026-09-04"]')


@check(
    "daily_returns works on whole columns and leaves the valuations unchanged",
    category="quality",
    concept="ds.numpy_vectorisation",
    feedback="Compute the returns with column arithmetic and `shift(1)`, not a loop over days. Set the index "
    "or convert columns on a copy (`valuations.copy()` or `set_index` without `inplace=True`): the caller's "
    "frame belongs to the caller.",
)
def returns_no_mutation(s):
    s.fn("daily_returns")
    expect.true(
        not s.uses_loop(within="daily_returns") and not s.uses_comprehension(within="daily_returns"),
        "`daily_returns` loops over the rows. Subtract, divide and `shift` whole columns instead.",
    )
    frame = valuations()
    s.fn("daily_returns")(frame)
    try:
        pd.testing.assert_frame_equal(frame, valuations())
    except AssertionError:
        raise CheckFailed("`daily_returns(valuations)` changed `valuations`: its columns or index are not as they were before the call.") from None


@check(
    "time_weighted_return chains the daily returns and annualises over calendar days",
    concept="fin.compounding",
    feedback="Multiply the growth factors (1 + daily return), subtract one, then raise one plus that to the "
    "power 365 / days, where days is the calendar days from the first date to the last.",
)
def twr(s):
    dates, returns = reference_returns()
    frame = valuations()
    days = (frame["date"].iloc[-1] - frame["date"].iloc[0]).days
    expected = float(np.prod(1 + returns)) ** (365 / days) - 1
    got = call(s, "time_weighted_return", valuations(), what="time_weighted_return(valuations)")
    expect.close(got, expected, tol=1e-10, what="time_weighted_return(valuations)")
    small = pd.DataFrame({
        "date": pd.to_datetime(["2025-01-01", "2025-07-02", "2026-01-01"]),
        "value": [100.0, 115.0, 126.5],
        "flow": [100.0, 5.0, 0.0],
    })
    what = "time_weighted_return(small), a year of +10% then +10% with 5 paid in half way"
    expect.close(call(s, "time_weighted_return", small, what=what), 0.21, tol=1e-10, what=what)


@check(
    "return_profile: the eight keys, a sample standard deviation and the share of bad days",
    concept="ds.scipy_stats",
    feedback="`std` is the sample standard deviation, `ddof=1` (NumPy's `std` defaults to `ddof=0`). "
    "`observed_tail` is the fraction of returns at or below the threshold, so `<=`, not `<`.",
)
def profile_basics(s):
    returns = [0.01, -0.02, 0.03, 0.0, -0.03]
    got = as_profile(s.call("return_profile", returns), "return_profile([0.01, -0.02, 0.03, 0.0, -0.03])")
    what = "return_profile([0.01, -0.02, 0.03, 0.0, -0.03])"
    expect.close(got["mean"], -0.002, tol=1e-12, what=what + '["mean"]')
    expect.close(got["std"], float(np.std(returns, ddof=1)), tol=1e-12, what=what + '["std"]')
    expect.close(got["worst_day"], -0.03, tol=1e-12, what=what + '["worst_day"]')
    expect.close(got["observed_tail"], 0.2, tol=1e-12, what=what + '["observed_tail"]')


@check(
    "return_profile: skewness and excess kurtosis as scipy.stats computes them",
    category="numerical",
    concept="ds.scipy_stats",
    feedback="Use `scipy.stats.skew` and `scipy.stats.kurtosis` with their defaults. pandas' `.skew()` and "
    "`.kurt()` apply a small-sample correction, and `kurtosis(..., fisher=False)` gives plain kurtosis, "
    "3 more than the excess.",
)
def profile_shape(s):
    _, returns = reference_returns()
    got = as_profile(call(s, "return_profile", pd.Series(returns), what="return_profile(returns)"), "return_profile(returns)")
    expect.close(got["skew"], float(stats.skew(returns)), tol=1e-9, what='return_profile(returns)["skew"]')
    expect.close(got["excess_kurtosis"], float(stats.kurtosis(returns)), tol=1e-9, what='return_profile(returns)["excess_kurtosis"]')


@check(
    "return_profile: the observed, normal and Student t tails, at the threshold given",
    category="numerical",
    concept="ds.scipy_stats",
    feedback="`normal_tail` is `stats.norm.cdf(threshold, loc=mean, scale=std)` with the sample mean and "
    "`ddof=1` standard deviation; `t_tail` is `stats.t.cdf(threshold, df, loc, scale)` with the three "
    "numbers `stats.t.fit(returns)` returns. Use the `threshold` argument, not a fixed -0.03.",
)
def profile_tails(s):
    _, returns = reference_returns()
    df, loc, scale = stats.t.fit(returns)
    mean, std = returns.mean(), returns.std(ddof=1)
    for threshold in (-0.03, -0.02):
        what = f"return_profile(returns, threshold={threshold})"
        got = as_profile(call(s, "return_profile", pd.Series(returns), threshold=threshold, what=what), what)
        expect.close(got["observed_tail"], float(np.mean(returns <= threshold)), tol=1e-12, what=what + '["observed_tail"]')
        expect.close(got["normal_tail"], float(stats.norm.cdf(threshold, mean, std)), tol=1e-10, what=what + '["normal_tail"]')
        expect.close(got["t_tail"], float(stats.t.cdf(threshold, df, loc, scale)), rel=1e-4, tol=1e-9, what=what + '["t_tail"]')


@check(
    "deposit_rate interpolates linearly between quotes, on any curve",
    concept="ds.scipy_interpolate",
    feedback="Between two quoted maturities the rate lies on the straight line joining them: 7 months is one "
    "sixth of the way from the 6-month quote to the 12-month quote. A quoted maturity returns its own rate.",
)
def rate_inside(s):
    s.expect_call("deposit_rate", TENORS, RATES, 7, returns=0.0395 - 0.0010 / 6, tol=1e-12)
    s.expect_call("deposit_rate", TENORS, RATES, 12, returns=0.0385, tol=1e-12)
    s.expect_call("deposit_rate", TENORS, RATES, 1, returns=0.0380, tol=1e-12)
    s.expect_call("deposit_rate", [1, 6, 12], [0.045, 0.047, 0.046], 9, returns=0.0465, tol=1e-12)


@check(
    "deposit_rate refuses maturities the firm has not quoted",
    category="edge",
    concept="ds.scipy_interpolate",
    feedback="Outside the quoted maturities there is nothing to interpolate between. `np.interp` silently "
    "repeats the end quote and `fill_value=\"extrapolate\"` invents a trend; the specification asks for "
    "`ValueError` instead.",
)
def rate_outside(s):
    f = s.fn("deposit_rate")
    expect.raises(ValueError, f, TENORS, RATES, 36, what="deposit_rate(tenors, rates, 36)")
    expect.raises(ValueError, f, TENORS, RATES, 0.5, what="deposit_rate(tenors, rates, 0.5)")
