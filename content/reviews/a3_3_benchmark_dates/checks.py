import csv

import pandas as pd

from qcheck import CheckFailed, check, expect, short

COLUMNS = ["fund", "benchmark", "gap"]


def read_column(path, column):
    with open(path, encoding="utf-8", newline="") as handle:
        return {row["date"]: float(row[column]) for row in csv.DictReader(handle)}


def as_series(values):
    return pd.Series(list(values.values()), index=pd.DatetimeIndex(pd.to_datetime(list(values)), name="date"), dtype="float64")


def reference(nav, benchmark):
    shared = sorted(set(nav) & set(benchmark))
    first = shared[0]
    rows = {}
    for date in shared:
        fund, index = nav[date] / nav[first], benchmark[date] / benchmark[first]
        rows[date] = (fund, index, fund - index)
    return rows


def run(s, nav, benchmark, what):
    function = s.fn("growth_on_common_dates")
    try:
        result = function(nav.copy(), benchmark.copy())
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    if not isinstance(result, pd.DataFrame):
        raise CheckFailed(f"`{what}` should return a DataFrame, but it returned {short(result)}.")
    if list(result.columns) != COLUMNS:
        raise CheckFailed(f"The columns of `{what}` should be {COLUMNS}; they are {list(result.columns)}.")
    if not isinstance(result.index, pd.DatetimeIndex):
        raise CheckFailed(f"`{what}` should be indexed by date, but its index is a {type(result.index).__name__}.")
    return result


def expect_rows(result, expected, what):
    got = [d.strftime("%Y-%m-%d") for d in result.index]
    if got != list(expected):
        extra = [d for d in got if d not in expected]
        missing = [d for d in expected if d not in set(got)]
        raise CheckFailed(
            f"`{what}` should have the {len(expected)} dates both series were published on; "
            + (f"it has dates only one was published on, starting {extra[:3]}" if extra else f"it lacks {missing[:3]}")
            + "."
        )
    for position, (date, values) in enumerate(expected.items()):
        for column, value in zip(COLUMNS, values):
            actual = result[column].iloc[position]
            if pd.isna(actual):
                raise CheckFailed(f'`{what}.loc["{date}", "{column}"]` is NaN.')
            expect.close(float(actual), value, tol=1e-12, what=f'{what}.loc["{date}", "{column}"]')


@check(
    "Only the dates both series were published on",
    concept="ds.pandas_index",
    feedback="`nav.align(benchmark, join=\"inner\")` keeps the shared dates. Dividing one Series by another "
    "aligns them too, but keeps every date with NaN on one side; `.to_numpy()` pairs rows, not days.",
)
def shared_dates(s):
    nav, benchmark = read_column("fund_nav.csv", "nav"), read_column("benchmark.csv", "level")
    what = "growth_on_common_dates(nav, benchmark)"
    result = run(s, as_series(nav), as_series(benchmark), what)
    expected = reference(nav, benchmark)
    got = [d.strftime("%Y-%m-%d") for d in result.index]
    for holiday in ["2026-06-19", "2026-07-03", "2026-08-31", "2026-09-07"]:
        expect.true(holiday not in got, f"`{what}` has a row for {holiday}, when one of the two series was not published.")
    expect.equal(len(result), len(expected), what=f"len({what})")


@check(
    "Both start at 1.0 on the first shared date, and the gap is fund minus benchmark",
    category="numerical",
    concept="ds.pandas_series",
    feedback="Rebase each Series on its own first value after aligning: `fund / fund.iloc[0]`. Rebasing "
    "before aligning can start one line on a date the other was not published.",
)
def rebased(s):
    nav, benchmark = read_column("fund_nav.csv", "nav"), read_column("benchmark.csv", "level")
    what = "growth_on_common_dates(nav, benchmark)"
    expect_rows(run(s, as_series(nav), as_series(benchmark), what), reference(nav, benchmark), what)


@check(
    "The Series passed in are left unchanged",
    category="quality",
    concept="ds.pandas_series",
    feedback="Divide into new Series; do not assign into, or divide in place, the ones you are given.",
)
def unchanged(s):
    nav = as_series(read_column("fund_nav.csv", "nav"))
    benchmark = as_series(read_column("benchmark.csv", "level"))
    before = (nav.copy(), benchmark.copy())
    try:
        s.fn("growth_on_common_dates")(nav, benchmark)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`growth_on_common_dates` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    for name, old, new in zip(["nav", "benchmark"], before, (nav, benchmark)):
        try:
            pd.testing.assert_series_equal(new, old)
        except AssertionError:
            raise CheckFailed(f"`growth_on_common_dates` changed the `{name}` Series it was given.") from None


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.pandas_index",
    feedback="A hidden pair of series begins on a date only one of them was published, so the first shared "
    "date is not the first date of either file. Rebase on the first date both share.",
)
def late_start(s):
    nav = {"2026-12-23": 51.00, "2026-12-24": 51.51, "2026-12-28": 51.20, "2026-12-29": 52.02}
    benchmark = {"2026-12-22": 3300.0, "2026-12-24": 3333.0, "2026-12-29": 3366.0, "2026-12-30": 3350.0}
    expect_rows(run(s, as_series(nav), as_series(benchmark), "growth_on_common_dates(...)"), reference(nav, benchmark), "the result")
