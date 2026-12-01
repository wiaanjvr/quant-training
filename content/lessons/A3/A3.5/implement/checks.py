import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect

_CACHE = {}


def long_prices(parse_dates=True):
    """prices.csv as the checks read it, a fresh copy every time."""
    if parse_dates not in _CACHE:
        _CACHE[parse_dates] = pd.read_csv("prices.csv", parse_dates=["date"] if parse_dates else None)
    return _CACHE[parse_dates].copy()


def reference_wide():
    """Independent route to the wide table: set_index and unstack rather than pivot."""
    return long_prices().set_index(["date", "ticker"])["close"].unstack().sort_index()


def reference_month_end():
    """Independent route to month-end prices: group on calendar month rather than resample."""
    wide = reference_wide()
    month_end = wide.groupby(wide.index.to_period("M")).last()
    month_end.index = month_end.index.to_timestamp(how="end").normalize()
    month_end.index.name = "date"
    return month_end


def reference_returns():
    month_end = reference_month_end()
    return (month_end / month_end.shift(1) - 1).iloc[1:]


def close(actual, expected, what, rel=1e-9):
    """expect.close, with numpy scalars shown as plain numbers in the message."""
    try:
        actual = float(actual)
    except (TypeError, ValueError):
        pass
    expect.close(actual, expected, rel=rel, what=what)


def label(value):
    if isinstance(value, pd.Timestamp):
        return str(value.date())
    return repr(value)


def as_frame(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned a {type(value).__name__}.")
    return value


def same_frame(actual, expected, what, rel=1e-9, hint=""):
    """Compare two frames by value, with messages that name the first thing that differs."""
    actual = as_frame(actual, what)
    if actual.shape != expected.shape:
        raise CheckFailed(
            f"`{what}` has {actual.shape[0]} rows and {actual.shape[1]} columns; it should have "
            f"{expected.shape[0]} rows and {expected.shape[1]} columns. {hint}".strip()
        )
    if list(actual.columns) != list(expected.columns):
        raise CheckFailed(
            f"The columns of `{what}` should be the tickers in alphabetical order, starting "
            f"{list(expected.columns)[:4]}; they start {list(actual.columns)[:4]}."
        )
    if isinstance(expected.index, pd.DatetimeIndex) and not isinstance(actual.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"The index of `{what}` should be a DatetimeIndex, but it is a {type(actual.index).__name__} "
            f"(its first label is {label(actual.index[0])}). Dates kept as text cannot be resampled or "
            "compared as dates: convert them with `pd.to_datetime`."
        )
    if not actual.index.equals(expected.index):
        for position, (got, want) in enumerate(zip(actual.index, expected.index)):
            if got != want:
                raise CheckFailed(
                    f"Row {position} of `{what}` is labelled {label(got)}; it should be labelled {label(want)}. {hint}".strip()
                )
    try:
        got = actual.to_numpy(dtype=float)
    except (TypeError, ValueError):
        raise CheckFailed(f"`{what}` should hold numbers, but some of its values are not numeric.") from None
    want = expected.to_numpy(dtype=float)
    nan_differs = np.isnan(got) != np.isnan(want)
    if nan_differs.any():
        row, column = np.argwhere(nan_differs)[0]
        where = f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]}"
        if np.isnan(want[row, column]):
            raise CheckFailed(f"{where} should be missing (NaN), but it is {float(got[row, column])!r}. {hint}".strip())
        raise CheckFailed(f"{where} should be {float(want[row, column])!r}, but it is missing (NaN). {hint}".strip())
    wrong = ~np.isclose(got, want, rtol=rel, atol=1e-12, equal_nan=True)
    if wrong.any():
        row, column = np.argwhere(wrong)[0]
        raise CheckFailed(
            f"`{what}` at {label(expected.index[row])}, column {expected.columns[column]} should be "
            f"{float(want[row, column])!r}, but it is {float(got[row, column])!r}. {hint}".strip()
        )


@check(
    "to_wide: one row per date and one column per ticker, with a sorted DatetimeIndex",
    concept="ds.pandas_reshape",
    feedback="`pivot(index=\"date\", columns=\"ticker\", values=\"close\")` turns the long table into the "
    "wide one: each distinct date becomes a row, each distinct ticker a column, and each close lands where "
    "its date and ticker meet.",
)
def wide_shape(s):
    wide = s.call("to_wide", long_prices())
    same_frame(wide, reference_wide(), "to_wide(prices)")
    close(wide.loc["2024-03-28", "ALD"], 40.98, what='to_wide(prices).loc["2024-03-28", "ALD"]')


@check(
    "to_wide: dates read as text still become a DatetimeIndex",
    category="edge",
    concept="ds.pandas_index",
    feedback="`pd.read_csv(\"prices.csv\")` without `parse_dates` leaves the dates as text, and text sorts "
    "and resamples as text. Convert the column with `pd.to_datetime` before pivoting, whichever form it "
    "arrives in.",
)
def text_dates(s):
    wide = as_frame(s.call("to_wide", long_prices(parse_dates=False)), 'to_wide(pd.read_csv("prices.csv"))')
    expect.true(
        isinstance(wide.index, pd.DatetimeIndex),
        "Given the table exactly as `pd.read_csv(\"prices.csv\")` reads it, with the dates as text, "
        f"`to_wide` returned an index of type {type(wide.index).__name__}. It should be a DatetimeIndex.",
    )
    expect.true(wide.index.is_monotonic_increasing, "The dates in the index should be in ascending order.")
    expect.equal(wide.index.name, "date", what="to_wide(prices).index.name")


@check(
    "to_wide does not change the table it is given",
    category="quality",
    concept="ds.pandas_reshape",
    feedback="Converting `prices[\"date\"]` in place changes the caller's table: the next function to read "
    "it finds dates where it expected text. Convert on a copy (`frame = prices.copy()`).",
)
def wide_no_mutation(s):
    original = long_prices(parse_dates=False)
    before = original.copy(deep=True)
    try:
        s.fn("to_wide")(original)
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"`to_wide(prices)` raised {type(error).__name__}: {error}") from None
    expect.true(
        original.equals(before) and list(original.columns) == list(before.columns),
        "After `to_wide(prices)` the table passed in has changed (a column was converted, added or removed). "
        "Callers do not expect their data to be modified: work on a copy.",
    )


@check(
    "to_wide: the same company twice on one date raises ValueError",
    category="edge",
    concept="ds.pandas_reshape",
    feedback="A vendor that resends a row with a different close has given you two answers for one cell. "
    "`pivot` refuses with a ValueError, which is what you want; `pivot_table` silently averages the two "
    "closes and the report shows a price that never traded.",
)
def duplicate_raises(s):
    sample = long_prices().head(120)
    resend = sample.iloc[[7]].copy()
    resend["close"] = resend["close"] * 1.10
    duplicated = pd.concat([sample, resend], ignore_index=True)
    what = "to_wide(prices)"
    try:
        result = s.fn("to_wide")(duplicated)
    except ValueError:
        return
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(
            f"Given a table in which one company appears twice on the same date, `{what}` raised "
            f"{type(error).__name__}: {error}. It should raise the ValueError that `pivot` raises."
        ) from None
    kind = type(result).__name__
    raise CheckFailed(
        f"Given a table in which one company appears twice on the same date with two different closes, "
        f"`{what}` returned a {kind} instead of raising ValueError. Something chose one of the two closes, "
        "or blended them, without telling anyone."
    )


@check(
    "month_end_prices: 36 calendar month-ends, each holding the month's last close",
    concept="ds.pandas_resample",
    feedback="`resample(\"ME\")` groups the rows by calendar month and labels each group with the month's "
    "last calendar day; `.last()` keeps the final close in each group. A mean, a first value, or month-start "
    "labels (\"MS\") all give a different table.",
)
def month_ends(s):
    month_end = s.call("month_end_prices", reference_wide())
    same_frame(
        month_end,
        reference_month_end(),
        "month_end_prices(wide)",
        hint="Each month is labelled with its last calendar day and holds the close of its last trading day.",
    )
    close(month_end.loc["2024-03-31", "ALD"], 40.76, what='month_end_prices(wide).loc["2024-03-31", "ALD"]')


@check(
    "monthly_returns: 35 month-end to month-end returns, as decimals",
    concept="ds.pandas_pct_change",
    feedback="A month's return is the month-end price divided by the previous month-end price, minus one. "
    "`pct_change` does exactly that from row to row. The first month-end has no previous one, so its row "
    "is dropped rather than kept as NaN.",
)
def returns_values(s):
    returns = s.call("monthly_returns", reference_month_end())
    same_frame(returns, reference_returns(), "monthly_returns(month_end)")
    close(returns.loc["2024-03-31", "ALD"], -0.06983112733911456, what='monthly_returns(month_end).loc["2024-03-31", "ALD"]')
    close(returns.loc["2023-12-31", "HLD"], 0.29831246597713656, what='monthly_returns(month_end).loc["2023-12-31", "HLD"]')


@check(
    "monthly_returns: the 35 months compound to the return over the whole period",
    category="numerical",
    concept="fin.compounding",
    feedback="Monthly returns chained together must reproduce the return from the first month-end to the "
    "last. If they do not, the returns were not measured from one month-end price to the next.",
)
def returns_compound(s):
    month_end = reference_month_end()
    returns = as_frame(s.call("monthly_returns", month_end), "monthly_returns(month_end)")
    for ticker in ["ALD", "AMM", "QWL"]:
        chained = float((1 + returns[ticker]).prod() - 1)
        whole = float(month_end[ticker].iloc[-1] / month_end[ticker].iloc[0] - 1)
        close(chained, whole, rel=1e-9, what=f'(1 + monthly_returns(month_end)["{ticker}"]).prod() - 1')


@check(
    "monthly_returns: a missing month-end price gives NaN, not 0.0",
    category="edge",
    concept="ds.pandas_pct_change",
    feedback="By default `pct_change` forward-fills a missing price first, so a month with no price shows "
    "a return of exactly 0.0 and the next month's return is measured from an older price. Neither number "
    "happened. `pct_change(fill_method=None)` leaves both months missing, which is the honest answer.",
)
def missing_month(s):
    index = pd.DatetimeIndex(["2026-01-31", "2026-02-28", "2026-03-31", "2026-04-30"], name="date")
    month_end = pd.DataFrame({"KEEP": [10.0, 11.0, 12.1, 12.1], "SUSP": [20.0, np.nan, 25.0, 30.0]}, index=index)
    expected = pd.DataFrame(
        {"KEEP": [0.1, 0.1, 0.0], "SUSP": [np.nan, np.nan, 0.2]}, index=index[1:]
    )
    returns = s.call("monthly_returns", month_end)
    same_frame(returns, expected, "monthly_returns(month_end) for a share with no February price")


@check(
    "to_long: 2,100 rows with the columns month, ticker and monthly_return, sorted",
    concept="ds.pandas_reshape",
    feedback="`reset_index()` turns the dates back into a column; `melt(id_vars=\"date\", var_name=\"ticker\", "
    "value_name=\"monthly_return\")` makes one row per date and ticker. Rename `date` to `month`, sort by "
    "month and ticker, and finish with `reset_index(drop=True)`.",
)
def long_table(s):
    returns = reference_returns()
    long = as_frame(s.call("to_long", returns), "to_long(returns)")
    expect.equal(list(long.columns), ["month", "ticker", "monthly_return"], what="list(to_long(returns).columns)")
    expect.equal(len(long), 35 * 60, what="len(to_long(returns))")
    expect.true(
        list(long.index) == list(range(len(long))),
        "The index of `to_long(returns)` should be 0, 1, 2, ... after sorting. Finish with `reset_index(drop=True)`.",
    )
    stacked = returns.stack().rename("monthly_return").reset_index()
    stacked.columns = ["month", "ticker", "monthly_return"]
    stacked = stacked.sort_values(["month", "ticker"]).reset_index(drop=True)
    months = pd.to_datetime(long["month"], errors="coerce")
    for position in [0, 1, 59, 60, 1000, len(long) - 1]:
        want = stacked.iloc[position]
        got = long.iloc[position]
        where = f"to_long(returns).iloc[{position}]"
        expect.true(
            months.iloc[position] == want["month"] and got["ticker"] == want["ticker"],
            f"`{where}` is month {label(months.iloc[position])}, ticker {got['ticker']}; it should be month "
            f"{want['month'].date()}, ticker {want['ticker']}. Sort by month first, then by ticker.",
        )
        close(got["monthly_return"], want["monthly_return"], rel=1e-9, what=f'{where}["monthly_return"]')


@check(
    "to_long: pivoting the long table back gives the returns again",
    category="numerical",
    concept="ds.pandas_reshape",
    feedback="Long and wide are two layouts of the same numbers. If pivoting your long table on month and "
    "ticker does not give back the wide returns, a value has been moved to the wrong month or company.",
)
def round_trip(s):
    returns = reference_returns()
    long = as_frame(s.call("to_long", returns), "to_long(returns)")
    try:
        back = long.pivot(index="month", columns="ticker", values="monthly_return")
    except Exception as error:  # noqa: BLE001
        raise CheckFailed(f"Pivoting `to_long(returns)` on month and ticker failed: {error}") from None
    back.index = pd.to_datetime(back.index)
    back.index.name = "date"
    back.columns.name = None
    expected = returns.copy()
    expected.columns.name = None
    same_frame(back, expected, 'to_long(returns).pivot(index="month", columns="ticker", values="monthly_return")')
