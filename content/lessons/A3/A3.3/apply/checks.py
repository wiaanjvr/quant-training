import csv
import math
from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import CheckFailed, check, expect, short

EXPORT = "exports/lse_amberley_2026-06.csv"
JOHANNESBURG = "prices/amberley_johannesburg.csv"
RATES = "prices/zar_per_gbp.csv"
LONDON_SHARES, JOHANNESBURG_SHARES = 24_000, 60_000
COLUMNS = ["london_close", "london_traded", "johannesburg_close", "zar_per_gbp", "value_zar"]

IN_FORCE = (
    "The statement calendar is Johannesburg's: its index is the table's index, every date and no other. "
    "London goes onto it with `london.reindex(dates, method=\"ffill\")`, which gives each date London's close "
    "that day or, when London was shut, its last close before. A plain `reindex` leaves NaN on London's "
    "holidays; an inner join drops Johannesburg dates; an outer join adds London-only dates."
)


def label(value):
    if isinstance(value, pd.DataFrame):
        return "<DataFrame>"
    if isinstance(value, pd.Series):
        return f"<Series {value.name}>" if value.name else "<Series>"
    return repr(value)


def call(s, name, *args):
    """Call the player's function with copies of the arguments; a failure names the call readably."""
    function = s.fn(name)
    try:
        return function(*[arg.copy() if isinstance(arg, (pd.Series, pd.DataFrame)) else arg for arg in args])
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        text = f"{name}({', '.join(label(arg) for arg in args)})"
        raise CheckFailed(f"`{text}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


# ---- independent reference: csv module, dicts keyed by ISO date text ---------------------------------
def iso(day_first):
    day, month, year = day_first.split("/")
    return f"{year}-{month}-{day}"


def reference_london():
    with open(EXPORT, encoding="utf-8", newline="") as handle:
        return {iso(row["Trade Date"]): float(row["Close (GBp)"].replace(",", "")) / 100 for row in csv.DictReader(handle)}


def read_column(path, column):
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["date"]: float(row[column]) for row in csv.DictReader(handle)}


def in_force(prices, dates):
    """For each date, the last price on or before it (None if there is none). Plain loops, no pandas."""
    known = sorted(prices)
    result = {}
    for date in dates:
        earlier = [d for d in known if d <= date]
        result[date] = prices[earlier[-1]] if earlier else None
    return result


def reference_table(london, johannesburg, rates, london_shares, johannesburg_shares):
    carried = in_force(london, list(johannesburg))
    rows = {}
    for date, close in johannesburg.items():
        london_close = carried[date]
        value = None if london_close is None else london_close * london_shares * rates[date] + close * johannesburg_shares
        rows[date] = {
            "london_close": london_close,
            "london_traded": date in london,
            "johannesburg_close": close,
            "zar_per_gbp": rates[date],
            "value_zar": value,
        }
    return rows


def as_series(values, name=None):
    return pd.Series(
        list(values.values()), index=pd.DatetimeIndex(pd.to_datetime(list(values)), name="date"), dtype="float64", name=name
    )


def inputs():
    return (
        as_series(reference_london(), "close"),
        as_series(read_column(JOHANNESBURG, "close"), "close"),
        as_series(read_column(RATES, "zar_per_gbp"), "zar_per_gbp"),
    )


def day(label):
    return pd.Timestamp(label).strftime("%Y-%m-%d")


def series_result(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.Series):
        raise CheckFailed(f"`{what}` should return a pandas Series, but it returned {short(value)} ({type(value).__name__}).")
    return value


def table_result(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    if not isinstance(value.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"The index of `{what}` should be Johannesburg's dates, but it is a {type(value.index).__name__} "
            f"starting {short(list(value.index[:3]))}."
        )
    missing = [c for c in COLUMNS if c not in value.columns]
    if missing:
        raise CheckFailed(f"`{what}` has no column {missing[0]!r}. Its columns are {list(value.columns)}.")
    return value


def expect_table(table, expected, what):
    got = [day(d) for d in table.index]
    want = list(expected)
    if got != want:
        extra = [d for d in got if d not in expected]
        missing = [d for d in want if d not in set(got)]
        detail = []
        if extra:
            detail.append(f"it has dates that are not Johannesburg business days, starting {extra[:3]}")
        if missing:
            detail.append(f"it lacks Johannesburg dates, starting {missing[:3]}")
        if not detail:
            detail.append("its dates are not in Johannesburg's order")
        raise CheckFailed(f"`{what}` should have one row for each of the {len(want)} Johannesburg dates; {'; '.join(detail)}.")
    for position, date in enumerate(want):
        row = expected[date]
        for column in ["london_close", "johannesburg_close", "zar_per_gbp", "value_zar"]:
            actual = table[column].iloc[position]
            label = f'{what}.loc["{date}", "{column}"]'
            if row[column] is None:
                if not pd.isna(actual):
                    shown = f"{float(actual):,.4f}" if isinstance(actual, (int, float, np.number)) else short(actual)
                    raise CheckFailed(
                        f"`{label}` should be NaN, because London has no close on or before {date}, but it is {shown}."
                    )
            else:
                if pd.isna(actual):
                    raise CheckFailed(f"`{label}` is NaN; it should be {row[column]!r}.")
                expect.close(float(actual), row[column], rel=1e-9, what=label)
        traded = table["london_traded"].iloc[position]
        expect.true(
            isinstance(traded, (bool, np.bool_)) and bool(traded) == row["london_traded"],
            f'`{what}.loc["{date}", "london_traded"]` should be {row["london_traded"]}, but it is {short(traded)}.',
        )


def write_file(name, text):
    Path(name).parent.mkdir(parents=True, exist_ok=True)
    with open(name, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


# ---- read_london ----------------------------------------------------------------------------------
@check(
    "read_london: one close per trading day, on the right dates",
    concept="ds.pandas_io",
    feedback="The export writes dates day first: 04/06/2026 is 4 June. Read naively, pandas either takes the "
    "first number for the month or, when a date such as 13/06/2026 cannot be a month, quietly leaves the "
    "whole column as text. `parse_dates=[...]` with `dayfirst=True` reads them as the London broker meant. "
    "If the function raised ValueError here, look at what type the SEDOL column was read as.",
)
def london_dates(s):
    what = f'read_london("{EXPORT}")'
    closes = series_result(call(s, "read_london", EXPORT), what)
    expect.true(
        isinstance(closes.index, pd.DatetimeIndex),
        f"The index of `{what}` should be a DatetimeIndex, but it is a {type(closes.index).__name__} starting "
        f"{short(list(closes.index[:2]))}.",
    )
    expect.equal(closes.index.name, "date", what=f"{what}.index.name")
    expected = reference_london()
    expect.equal(len(closes), len(expected), what=f"len({what})")
    expect.equal([day(d) for d in closes.index], list(expected), what=f"the dates of {what}")


@check(
    "read_london: closes in pounds, as floats",
    category="numerical",
    concept="ds.pandas_io",
    feedback="`\"1,082.30\"` is text to `read_csv` until `thousands=\",\"` says what the comma is, and the "
    "column's dtype then stays `object`. The broker quotes in pence, as the London Stock Exchange does: "
    "100 pence make a pound, and the statements value London shares in pounds.",
)
def london_pounds(s):
    what = f'read_london("{EXPORT}")'
    closes = series_result(call(s, "read_london", EXPORT), what)
    expect.true(str(closes.dtype) == "float64", f"`{what}` should hold floats, but its dtype is {closes.dtype}.")
    expected = reference_london()
    expect.equal(len(closes), len(expected), what=f"len({what})")
    for date, actual in zip(expected, closes.to_numpy()):
        expect.close(float(actual), expected[date], rel=1e-9, what=f'{what} on {date}')


@check(
    "read_london refuses an export for another line",
    category="edge",
    concept="ds.pandas_io",
    feedback="A SEDOL is an identifier: read it with `dtype={\"SEDOL\": str}` so that `0841273` keeps its "
    "leading zero, then compare it with the text `\"0841273\"`. Read as a number it becomes 841273, which "
    "equals neither the right code nor a wrong one written as text.",
)
def london_sedol(s):
    write_file(
        "check_exports/lse_other.csv",
        'Trade Date,SEDOL,Close (GBp)\n01/06/2026,0841273,"1,044.00"\n02/06/2026,0841274,"1,048.00"\n',
    )
    error = expect.raises(ValueError, s.fn("read_london"), "check_exports/lse_other.csv", what='read_london("check_exports/lse_other.csv")')
    expect.true(
        "0841274" in str(error),
        f"`read_london` raised ValueError with the message {str(error)!r}. Say what was found: the message "
        "should contain the unexpected SEDOL, 0841274, with its leading zero.",
    )


# ---- statement_table ------------------------------------------------------------------------------
@check(
    "statement_table: one row per Johannesburg business day, columns in order",
    concept="ds.pandas_dataframe",
    feedback=IN_FORCE,
)
def table_dates(s):
    london, johannesburg, rates = inputs()
    what = "statement_table(london, johannesburg, zar_per_gbp, 24_000, 60_000)"
    table = table_result(call(s, "statement_table", london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES), what)
    expect.equal(list(table.columns), COLUMNS, what=f"list({what}.columns)")
    expect.equal(len(table), len(johannesburg), what=f"len({what})")
    expect.equal([day(d) for d in table.index], [day(d) for d in johannesburg.index], what=f"the dates of {what}")


@check(
    "statement_table: on 31 August London is shut and Friday's close is in force",
    concept="ds.pandas_index",
    feedback=IN_FORCE,
)
def table_carry(s):
    london, johannesburg, rates = inputs()
    what = "statement_table(london, johannesburg, zar_per_gbp, 24_000, 60_000)"
    table = table_result(call(s, "statement_table", london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES), what)
    row = [day(d) for d in table.index].index("2026-08-31") if "2026-08-31" in [day(d) for d in table.index] else None
    expect.true(row is not None, f"`{what}` has no row for 31 August, a Johannesburg business day.")
    carried = table["london_close"].iloc[row]
    expect.true(not pd.isna(carried), f'`{what}.loc["2026-08-31", "london_close"]` is NaN; it should be the close of Friday 28 August.')
    expect.close(float(carried), float(london.loc["2026-08-28"]), what=f'{what}.loc["2026-08-31", "london_close"]')
    flags = [bool(x) for x in table["london_traded"]]
    not_traded = [day(d) for d, flag in zip(table.index, flags) if not flag]
    expect.equal(not_traded, ["2026-08-31"], what=f"the dates on which {what} says London did not trade")


@check(
    "statement_table: every value from that date's prices and rate",
    category="numerical",
    concept="ds.pandas_series",
    feedback="London close in force x London shares x the date's rate, plus Johannesburg close x "
    "Johannesburg shares. Take the rates by date (`.loc` at Johannesburg's dates), not by position: the "
    "rates file has every weekday.",
)
def table_values(s):
    london, johannesburg, rates = inputs()
    what = "statement_table(london, johannesburg, zar_per_gbp, 24_000, 60_000)"
    table = table_result(call(s, "statement_table", london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES), what)
    expected = reference_table(reference_london(), read_column(JOHANNESBURG, "close"), read_column(RATES, "zar_per_gbp"), LONDON_SHARES, JOHANNESBURG_SHARES)
    expect_table(table, expected, what)


@check(
    "statement_table: a date before London's first close has no London price and no value",
    category="edge",
    concept="ds.pandas_index",
    feedback="`reindex(..., method=\"ffill\")` carries a close forward, never backward, so a date before the "
    "first London close stays NaN, and so does its value. Filling it with zero, or with a later close, "
    "would put a number on a statement that nobody quoted.",
)
def table_before_first_close(s):
    london = as_series({"2026-06-03": 10.72, "2026-06-04": 10.82}, "close")
    johannesburg = as_series({"2026-06-02": 241.10, "2026-06-03": 243.05, "2026-06-04": 244.62}, "close")
    rates = as_series({"2026-06-02": 22.70, "2026-06-03": 22.68, "2026-06-04": 22.75}, "zar_per_gbp")
    what = "statement_table(...) when Johannesburg's first date comes before London's"
    table = table_result(call(s, "statement_table", london, johannesburg, rates, 100, 200), what)
    expected = reference_table(
        {"2026-06-03": 10.72, "2026-06-04": 10.82},
        {"2026-06-02": 241.10, "2026-06-03": 243.05, "2026-06-04": 244.62},
        {"2026-06-02": 22.70, "2026-06-03": 22.68, "2026-06-04": 22.75},
        100,
        200,
    )
    expect_table(table, expected, what)


@check(
    "statement_table leaves the Series it is given unchanged",
    category="quality",
    concept="ds.pandas_series",
    feedback="Build the table from new objects. Reindexing returns a new Series; assigning into the ones "
    "you were given, or sorting them in place, changes the caller's data.",
)
def table_inputs_unchanged(s):
    london, johannesburg, rates = inputs()
    copies = [london.copy(), johannesburg.copy(), rates.copy()]
    try:
        s.fn("statement_table")(london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`statement_table(...)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for name, before, after in zip(["london", "johannesburg", "zar_per_gbp"], copies, [london, johannesburg, rates]):
        try:
            pd.testing.assert_series_equal(after, before, check_exact=False)
        except AssertionError:
            raise CheckFailed(f"`statement_table` changed the `{name}` Series it was given.") from None


# ---- save_table -----------------------------------------------------------------------------------
@check(
    "save_table: Parquet that reads back as the same table, in a folder it creates",
    concept="ds.pandas_io",
    feedback="`table.to_parquet(path)` keeps the index, the column names and every dtype, dates and "
    "booleans included; `index=False` would throw the dates away, and CSV would turn them into text. "
    "Create the folder first with `Path(path).parent.mkdir(parents=True, exist_ok=True)`.",
)
def save_round_trip(s):
    dates = pd.DatetimeIndex(pd.to_datetime(["2026-08-28", "2026-08-31", "2026-09-01"]), name="date")
    table = pd.DataFrame(
        {
            "london_close": [12.807, 12.807, 13.097],
            "london_traded": [True, False, True],
            "johannesburg_close": [258.04, 259.11, 257.20],
            "zar_per_gbp": [20.6429, 20.4388, 20.3366],
            "value_zar": [22193969.18, 22320226.37, 22398562.06],
        },
        index=dates,
    )
    path = "check_reports/2026/statements.parquet"
    call(s, "save_table", table, path)
    expect.true(Path(path).exists(), f"`save_table(table, \"{path}\")` did not create the file.")
    try:
        back = pd.read_parquet(path)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`pd.read_parquet(\"{path}\")` could not read the file save_table wrote: {type(exc).__name__}.") from None
    if not isinstance(back.index, pd.DatetimeIndex):
        raise CheckFailed(f"Read back, the table's index is a {type(back.index).__name__}, not the dates. Was the index written?")
    try:
        pd.testing.assert_frame_equal(back, table, check_exact=False, check_freq=False)
    except AssertionError as error:
        first = str(error).strip().splitlines()[0]
        raise CheckFailed(f"Read back with `pd.read_parquet`, the table is not the one that was saved: {first}") from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden case covers a month in which London is shut for two days running while Johannesburg "
    "trades on one of them, Johannesburg is shut on a day London trades, and the rates run beyond both "
    "files. Johannesburg's dates are the calendar, London's last close carries across weekends and "
    "holidays alike, and `london_traded` must be False exactly where a close was carried.",
)
def december(s):
    weekdays = [day(d) for d in pd.bdate_range("2026-12-14", "2026-12-31")]
    london_days = [d for d in weekdays if d not in ("2026-12-25", "2026-12-28")]
    johannesburg_days = [d for d in weekdays if d not in ("2026-12-16", "2026-12-25")]
    london = {d: round(11.5 + 0.021 * i, 3) for i, d in enumerate(london_days)}
    johannesburg = {d: round(262.0 - 0.83 * i, 2) for i, d in enumerate(johannesburg_days)}
    rates = {day(d): round(21.9 + 0.017 * i, 4) for i, d in enumerate(pd.bdate_range("2026-12-10", "2027-01-08"))}
    table = table_result(
        call(s, "statement_table", as_series(london, "close"), as_series(johannesburg, "close"), as_series(rates, "zar_per_gbp"), 5_000, 12_000),
        "statement_table(...)",
    )
    expect_table(table, reference_table(london, johannesburg, rates, 5_000, 12_000), "statement_table(...)")
