import math

import pandas as pd

from qcheck import CheckFailed, check, expect


def fx():
    return pd.read_csv("fx_rates.csv")


def result_of(s, *args):
    what = "currency_volatility(fx" + (f", {args[0]}" if args else "") + ")"
    value = s.call("currency_volatility", fx(), *args)
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(value).__name__}.")
    if list(value.columns) != ["EUR", "GBP", "ZAR"]:
        raise CheckFailed(f"The columns of `{what}` should be ['EUR', 'GBP', 'ZAR']; they are {list(value.columns)}.")
    if not isinstance(value.index, pd.DatetimeIndex):
        raise CheckFailed(f"The index of `{what}` should be a DatetimeIndex, but it is a {type(value.index).__name__}.")
    return value, what


def cell(frame, day, currency, what):
    try:
        return float(frame.loc[day, currency])
    except KeyError:
        raise CheckFailed(f"`{what}` has no row for {day}.") from None


@check(
    "One row per business day after the first, one column per currency",
    concept="ds.pandas_reshape",
    feedback="Pivot the long table so that each currency becomes a column and each date a row; daily "
    "returns then leave out the first date, which has nothing before it.",
)
def shape(s):
    result, what = result_of(s)
    expect.equal(result.shape, (782, 3), what=f"{what}.shape")
    expect.equal(str(result.index[0].date()), "2023-11-02", what=f"the first date of {what}")


@check(
    "Rolling sample standard deviation times the square root of 252",
    concept="ds.pandas_rolling",
    feedback="`returns.rolling(window).std()` is the sample standard deviation (ddof=1) of each trailing "
    "window of daily returns; multiplying by the square root of 252 annualises it. Returns, not rates: "
    "the volatility of the level itself means nothing.",
)
def values(s):
    result, what = result_of(s)
    expect.close(cell(result, "2026-10-30", "ZAR", what), 0.10758328071650801, rel=1e-9, what=f'{what}.loc["2026-10-30", "ZAR"]')
    expect.close(cell(result, "2026-10-30", "GBP", what), 0.07172377329857439, rel=1e-9, what=f'{what}.loc["2026-10-30", "GBP"]')


@check(
    "The window is respected, the warm-up is NaN, and fx is unchanged",
    category="edge",
    concept="ds.pandas_rolling",
    feedback="Use the `window` argument rather than a fixed 63, and leave `min_periods` at its default so "
    "that a figure appears only once a full window of returns exists. Convert dates on a copy of `fx`.",
)
def window(s):
    data = fx()
    before = data.copy(deep=True)
    try:
        s.fn("currency_volatility")(data, 21)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`currency_volatility(fx, 21)` raised {type(error).__name__}: {error}") from None
    expect.true(data.equals(before), "`currency_volatility` changed the `fx` table it was given.")
    result, what = result_of(s, 21)
    expect.close(cell(result, "2025-11-28", "ZAR", what), 0.15132154074000356, rel=1e-9, what=f'{what}.loc["2025-11-28", "ZAR"]')
    leading = int(result["EUR"].isna().sum())
    expect.true(
        leading == 20 and not math.isnan(float(result["EUR"].iloc[20])),
        f"With a 21-day window the first 20 rows should be NaN and only those; `{what}[\"EUR\"]` has {leading}.",
    )
