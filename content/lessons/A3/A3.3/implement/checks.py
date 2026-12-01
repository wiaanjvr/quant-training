import csv
import math

import pandas as pd

from qcheck import CheckFailed, check, expect, short

LONDON = "prices/amberley_london.csv"
JOHANNESBURG = "prices/amberley_johannesburg.csv"
RATES = "prices/zar_per_gbp.csv"
LONDON_SHARES, JOHANNESBURG_SHARES = 24_000, 60_000

ALIGNMENT = (
    "Every value must come from prices and a rate of one and the same date, and only from dates both "
    "exchanges traded. Three quiet ways to miss: `.to_numpy()` or row numbers pair by position; a plain "
    "`london + johannesburg` keeps every date and leaves `NaN` on the days one market was shut; and "
    "`add(..., fill_value=0)` values a shut market at zero. `london.align(johannesburg, join=\"inner\")` "
    "chooses the shared dates on purpose."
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


# ---- independent reference: the csv module and dicts keyed by date text ----------------------------
def read_column(path, column):
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["date"]: float(row[column]) for row in csv.DictReader(handle)}


def day(label):
    return pd.Timestamp(label).strftime("%Y-%m-%d")


def days(index):
    return [day(label) for label in index]


def reference():
    london = read_column(LONDON, "close")
    johannesburg = read_column(JOHANNESBURG, "close")
    rates = read_column(RATES, "zar_per_gbp")
    shared = sorted(set(london) & set(johannesburg))
    value = {
        date: london[date] * LONDON_SHARES * rates[date] + johannesburg[date] * JOHANNESBURG_SHARES
        for date in shared
    }
    return london, johannesburg, rates, value


def as_series(values):
    """A Series built by the checks, so that a broken load_series cannot break the other checks."""
    return pd.Series(
        list(values.values()), index=pd.DatetimeIndex(pd.to_datetime(list(values)), name="date"), dtype="float64"
    )


def inputs():
    london, johannesburg, rates, _ = reference()
    return as_series(london), as_series(johannesburg), as_series(rates)


def series_result(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if isinstance(value, pd.DataFrame) and value.shape[1] == 1:
        raise CheckFailed(f"`{what}` returned a one-column DataFrame. Select the column with `[column]` to get a Series.")
    if not isinstance(value, pd.Series):
        raise CheckFailed(f"`{what}` should return a pandas Series, but it returned {short(value)} ({type(value).__name__}).")
    return value


def frame_result(value, what):
    if value is None:
        raise CheckFailed(f"`{what}` returned None. Does the function end with `return`?")
    if not isinstance(value, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(value)} ({type(value).__name__}).")
    return value


def require_dates(series, what):
    if not isinstance(series.index, pd.DatetimeIndex):
        raise CheckFailed(
            f"The index of `{what}` should be dates, but it is a {type(series.index).__name__} whose first labels "
            f"are {short(list(series.index[:3]))}. A result labelled by row number was paired by position."
        )


def expect_values(series, expected, what, rel=1e-9):
    """series must hold exactly the dates of `expected` (a dict), with matching values."""
    require_dates(series, what)
    got = days(series.index)
    want = sorted(expected)
    if got != want:
        extra = [d for d in got if d not in expected]
        missing = [d for d in want if d not in set(got)]
        detail = []
        if extra:
            detail.append(f"it has {len(extra)} date(s) it should not, starting {extra[:3]}")
        if missing:
            detail.append(f"it lacks {len(missing)} date(s) it should have, starting {missing[:3]}")
        if not detail:
            detail.append("its dates are not in ascending order")
        raise CheckFailed(f"`{what}` should have {len(want)} dates; {'; '.join(detail)}.")
    for label, actual in zip(got, series.to_numpy()):
        try:
            actual = float(actual)
        except (TypeError, ValueError):
            raise CheckFailed(f"`{what}` on {label} is {short(actual)}, which is not a number.") from None
        if math.isnan(actual):
            raise CheckFailed(f"`{what}` is NaN on {label}; it should be {expected[label]:,.2f}.")
        expect.close(actual, expected[label], rel=rel, what=f"{what} on {label}")


# ---- load_series ------------------------------------------------------------------------------
@check(
    "load_series: London's closes as floats, indexed by date",
    concept="ds.pandas_io",
    feedback="`pd.read_csv(path, parse_dates=[\"date\"], index_col=\"date\")` makes the dates real dates and "
    "makes them the index. Without `index_col` the index is the row number, and every later calculation "
    "aligns rows instead of days.",
)
def load_london(s):
    what = f'load_series("{LONDON}", "close")'
    series = series_result(call(s, "load_series", LONDON, "close"), what)
    expect.true(
        isinstance(series.index, pd.DatetimeIndex),
        f"The index of `{what}` should be a DatetimeIndex, but it is a {type(series.index).__name__} "
        f"whose first label is {short(series.index[0]) if len(series) else 'missing'}.",
    )
    expect.equal(series.index.name, "date", what=f"{what}.index.name")
    expect.true(
        str(series.dtype) == "float64",
        f"`{what}` should hold floats (float64), but its dtype is {series.dtype}.",
    )
    london, _, _, _ = reference()
    expect_values(series, london, what)


@check(
    "load_series: the rates file, including days both exchanges were shut",
    category="edge",
    concept="ds.pandas_io",
    feedback="`load_series` should work for any file with a `date` column and the column you name. The "
    "currency market trades on Good Friday, when both exchanges are shut, so the rates file has more dates "
    "than either price file.",
)
def load_rates(s):
    what = f'load_series("{RATES}", "zar_per_gbp")'
    series = series_result(call(s, "load_series", RATES, "zar_per_gbp"), what)
    expect.true(isinstance(series.index, pd.DatetimeIndex), f"The index of `{what}` should be a DatetimeIndex.")
    _, _, rates, _ = reference()
    expect_values(series, rates, what)
    expect.close(float(series.loc["2026-04-03"]), rates["2026-04-03"], what=f'{what}.loc["2026-04-03"]')


# ---- pair_by_row ----------------------------------------------------------------------------------
@check(
    "pair_by_row: the spreadsheet's pairing, row by row",
    concept="ds.numpy_indexing",
    feedback="The point of this function is to ignore the dates. `london.iloc[:n].to_numpy()` is the first n "
    "closes as a bare array, so pandas has no labels to align. Pass `index=london.index[:n]` to the "
    "DataFrame, and take `johannesburg_date` from `johannesburg.index[:n]`.",
)
def pairs_by_position(s):
    london, johannesburg, _ = inputs()
    what = "pair_by_row(london, johannesburg)"
    pairs = frame_result(call(s, "pair_by_row", london, johannesburg), what)
    expect.equal(sorted(pairs.columns), ["johannesburg_close", "johannesburg_date", "london_close"], what=f"sorted({what}.columns)")
    expect.equal(len(pairs), 61, what=f"len({what})")
    expect.equal(days(pairs.index), days(london.index), what=f"the dates in the index of {what}, as text")
    row = list(pairs.index).index(pd.Timestamp("2026-04-27"))
    expect.close(float(pairs["london_close"].iloc[row]), float(london.loc["2026-04-27"]), what=f'{what}.loc["2026-04-27", "london_close"]')
    expect.close(
        float(pairs["johannesburg_close"].iloc[row]),
        float(johannesburg.loc["2026-04-28"]),
        what=f'{what}.loc["2026-04-27", "johannesburg_close"]',
    )
    expect.equal(day(pairs["johannesburg_date"].iloc[row]), "2026-04-28", what=f'{what}.loc["2026-04-27", "johannesburg_date"]')


@check(
    "pair_by_row shows how far the damage went: nineteen rows paired different days",
    concept="ds.pandas_index",
    feedback="Compare each row's index label with its `johannesburg_date`. They differ from Freedom Day, "
    "27 April, until the English bank holiday on 25 May happens to bring the two files back in step.",
)
def pairs_show_damage(s):
    london, johannesburg, _ = inputs()
    pairs = frame_result(call(s, "pair_by_row", london, johannesburg), "pair_by_row(london, johannesburg)")
    mismatched = [
        label for label, other in zip(days(pairs.index), [day(x) for x in pairs["johannesburg_date"]]) if label != other
    ]
    expect.equal(len(mismatched), 19, what="the number of rows whose johannesburg_date differs from the London date")
    expect.equal((mismatched[0], mismatched[-1]), ("2026-04-27", "2026-05-22"), what="the first and last mismatched London dates")


@check(
    "pair_by_row stops at the shorter Series",
    category="edge",
    concept="ds.pandas_dataframe",
    feedback="When one file is shorter the spreadsheet simply runs out of rows. Take the first "
    "`n = min(len(london), len(johannesburg))` values of each, and index the result by London's first n dates.",
)
def pairs_unequal(s):
    london = pd.Series(
        [10.10, 10.20, 10.30, 10.40, 10.50],
        index=pd.DatetimeIndex(pd.to_datetime(["2026-09-21", "2026-09-22", "2026-09-23", "2026-09-24", "2026-09-25"]), name="date"),
    )
    johannesburg = pd.Series(
        [240.0, 241.0, 242.0, 244.0],
        index=pd.DatetimeIndex(pd.to_datetime(["2026-09-21", "2026-09-22", "2026-09-23", "2026-09-25"]), name="date"),
    )
    what = "pair_by_row(london, johannesburg) with five London closes and four Johannesburg closes"
    pairs = frame_result(call(s, "pair_by_row", london, johannesburg), what)
    expect.equal(len(pairs), 4, what=f"the number of rows of {what}")
    expect.equal(days(pairs.index), ["2026-09-21", "2026-09-22", "2026-09-23", "2026-09-24"], what="its index")
    expect.close(float(pairs["johannesburg_close"].iloc[3]), 244.0, what="the Johannesburg close beside 24 September")
    expect.equal(day(pairs["johannesburg_date"].iloc[3]), "2026-09-25", what="the johannesburg_date beside 24 September")


# ---- closed_days ----------------------------------------------------------------------------------
@check(
    "closed_days: the dates each exchange was shut while the other traded",
    concept="py.dicts",
    feedback="`a.index.difference(b.index)` gives the labels in `a` that are not in `b`. Under `\"london\"` "
    "go the dates London was shut, which are dates Johannesburg has and London lacks: "
    "`johannesburg.index.difference(london.index)`. The other key is the reverse.",
)
def closed(s):
    london, johannesburg, _ = inputs()
    what = "closed_days(london, johannesburg)"
    result = call(s, "closed_days", london, johannesburg)
    expect.is_type(result, dict, what=what)
    expect.equal(sorted(result), ["johannesburg", "london"], what=f"sorted({what})")
    expect.equal(sorted(days(result["london"])), ["2026-05-04", "2026-05-25"], what=f'{what}["london"]')
    expect.equal(sorted(days(result["johannesburg"])), ["2026-04-27", "2026-05-01"], what=f'{what}["johannesburg"]')


# ---- holding_value --------------------------------------------------------------------------------
@check(
    "holding_value: only the 59 dates both exchanges traded, with no NaN",
    concept="ds.pandas_index",
    feedback=ALIGNMENT,
)
def value_dates(s):
    london, johannesburg, rates = inputs()
    what = "holding_value(london, johannesburg, zar_per_gbp, 24_000, 60_000)"
    value = series_result(call(s, "holding_value", london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES), what)
    _, _, _, expected = reference()
    require_dates(value, what)
    got = days(value.index)
    for holiday, name in [("2026-04-27", "Freedom Day"), ("2026-05-04", "the early May bank holiday")]:
        if holiday in got:
            shown = float(value.to_numpy()[got.index(holiday)])
            shown = "NaN" if math.isnan(shown) else f"{shown:,.2f}"
            raise CheckFailed(
                f"`{what}` has a value on {holiday}, {name}, when one of the two exchanges was shut. That "
                f"value is {shown}."
            )
    expect.equal(len(value), len(expected), what=f"len({what})")
    expect.equal(got, sorted(expected), what=f"the dates of {what}")
    expect.true(int(value.isna().sum()) == 0, f"`{what}` contains NaN.")


@check(
    "holding_value: each value is built from one date's prices and rate",
    category="numerical",
    concept="ds.pandas_series",
    feedback="London close x London shares x that day's rand per pound, plus Johannesburg close x "
    "Johannesburg shares. If only some dates are wrong, look at where the rates come from: they must be "
    "taken by date (`zar_per_gbp.loc[dates]`), not by position, because the rates file has more rows "
    "than either price file.",
)
def value_numbers(s):
    london, johannesburg, rates = inputs()
    what = "holding_value(london, johannesburg, zar_per_gbp, 24_000, 60_000)"
    value = series_result(call(s, "holding_value", london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES), what)
    _, _, _, expected = reference()
    expect_values(value, expected, what, rel=1e-9)


@check(
    "holding_value leaves the Series it is given unchanged",
    category="quality",
    concept="ds.pandas_series",
    feedback="Callers keep using their price Series after your function returns. Build new Series with "
    "`*` and `+` instead of changing the ones you were given (`london *= ...` or assigning into them).",
)
def value_inputs_unchanged(s):
    london, johannesburg, rates = inputs()
    copies = [london.copy(), johannesburg.copy(), rates.copy()]
    try:
        s.fn("holding_value")(london, johannesburg, rates, LONDON_SHARES, JOHANNESBURG_SHARES)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`holding_value(...)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for name, before, after in zip(["london", "johannesburg", "zar_per_gbp"], copies, [london, johannesburg, rates]):
        try:
            pd.testing.assert_series_equal(after, before, check_exact=False)
        except AssertionError:
            raise CheckFailed(f"`holding_value` changed the `{name}` Series it was given.") from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden case uses another month, where the two exchanges close on different days, the files "
    "have different lengths, and the rates file starts earlier and ends later than either. Pairing by "
    "position must follow the rows exactly, and the value must use only dates both exchanges traded, with "
    "the rate of that same date.",
)
def other_calendars(s):
    weekdays = pd.bdate_range("2026-12-01", "2026-12-31")
    london_days = [d for d in weekdays if d.strftime("%m-%d") not in ("12-25", "12-28")]
    johannesburg_days = [d for d in weekdays if d.strftime("%m-%d") not in ("12-16", "12-25")]
    rate_days = pd.bdate_range("2026-11-27", "2027-01-05")
    london_values = {day(d): round(12.0 + 0.013 * i, 3) for i, d in enumerate(london_days)}
    johannesburg_values = {day(d): round(250.0 + 0.71 * i, 2) for i, d in enumerate(johannesburg_days)}
    rate_values = {day(d): round(23.10 + 0.0123 * i, 4) for i, d in enumerate(rate_days)}
    london, johannesburg, rates = as_series(london_values), as_series(johannesburg_values), as_series(rate_values)

    pairs = frame_result(call(s, "pair_by_row", london, johannesburg), "pair_by_row(...)")
    n = min(len(london_days), len(johannesburg_days))
    expect.equal(len(pairs), n, what="the number of rows paired")
    expect.equal(days(pairs.index), [day(d) for d in london_days[:n]], what="the dates of the pairs")
    expect.seq_close(list(pairs["johannesburg_close"]), list(johannesburg_values.values())[:n], tol=1e-9, what="the Johannesburg closes paired")

    shared = sorted(set(london_values) & set(johannesburg_values))
    expected = {
        d: london_values[d] * 15_000 * rate_values[d] + johannesburg_values[d] * 40_000 for d in shared
    }
    value = series_result(call(s, "holding_value", london, johannesburg, rates, 15_000, 40_000), "holding_value(...)")
    expect_values(value, expected, "the value", rel=1e-9)
