import csv
import inspect
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from qcheck import CheckFailed, check, expect, short

NAN = float("nan")
NAME = "sector_zscores"


# ---- an independent reference: plain Python arithmetic ----------------------------------------------


def missing(value):
    return value is None or (isinstance(value, float) and math.isnan(value))


def quantile(values, q):
    """Linear interpolation between the two nearest ranks, as pandas does by default."""
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def expected_zscores(universe, columns, limits=(0.05, 0.95)):
    """{ticker: {column: z}} computed with loops over the rows of a small DataFrame."""
    rows = [(ticker, row["sector"], row) for ticker, row in universe.iterrows()]
    result = {ticker: {} for ticker, _, _ in rows}
    for column in columns:
        defined = [float(row[column]) for _, _, row in rows if not missing(float(row[column]))]
        if defined:
            low, high = quantile(defined, limits[0]), quantile(defined, limits[1])
        groups = {}
        for ticker, sector, row in rows:
            value = float(row[column])
            if not missing(value):
                groups.setdefault(sector, []).append(min(max(value, low), high))
        stats = {}
        for sector, values in groups.items():
            if len(values) < 2 or min(values) == max(values):
                stats[sector] = None  # no spread to measure against
            else:
                mean = sum(values) / len(values)
                spread = math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
                stats[sector] = (mean, spread)
        for ticker, sector, row in rows:
            value = float(row[column])
            if missing(value) or stats[sector] is None:
                result[ticker][column] = NAN
            else:
                mean, spread = stats[sector]
                result[ticker][column] = (min(max(value, low), high) - mean) / spread
    return result


def ratio(top, bottom):
    if missing(top) or missing(bottom) or bottom <= 0:
        return NAN
    return top / bottom


def real_universe():
    """The FY2025 universe, built from the three files with the csv module."""
    with open("securities.csv", encoding="utf-8", newline="") as handle:
        securities = list(csv.DictReader(handle))
    statements = {}
    with open("fundamentals.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["fiscal_year"] == "2025":
                statements[row["ticker"]] = {k: float(v) for k, v in row.items() if k not in ("ticker", "fiscal_year")}
    latest = {}
    with open("prices.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["ticker"] not in latest or row["date"] > latest[row["ticker"]][0]:
                latest[row["ticker"]] = (row["date"], float(row["close"]))
    records = []
    for security in sorted(securities, key=lambda item: item["ticker"]):
        f = statements[security["ticker"]]
        date, close = latest[security["ticker"]]
        cap = close * f["shares_m"]
        records.append(
            {
                "ticker": security["ticker"],
                "name": security["name"],
                "sector": security["sector"],
                "currency": security["currency"],
                "price_date": pd.Timestamp(date),
                "close": close,
                "market_cap_m": cap,
                "pe": ratio(cap, f["net_income_m"]),
                "pb": ratio(cap, f["total_equity_m"]),
                "ev_ebitda": NAN if security["sector"] == "Financials" else ratio(cap + f["total_debt_m"], f["ebitda_m"]),
                "fcf_yield": ratio(f["free_cash_flow_m"], cap),
                "dividend_yield": ratio(f["dividend_per_share"], close),
                "roe": ratio(f["net_income_m"], f["total_equity_m"]),
                "debt_to_equity": ratio(f["total_debt_m"], f["total_equity_m"]),
            }
        )
    return pd.DataFrame(records).set_index("ticker")


def small_universe(rows):
    """rows: (ticker, sector, pe, roe)."""
    frame = pd.DataFrame(rows, columns=["ticker", "sector", "pe", "roe"]).set_index("ticker")
    frame.insert(0, "name", [f"{ticker} plc" for ticker in frame.index])
    return frame


# ---- helpers ----------------------------------------------------------------------------------------


def zscores_of(s, universe, columns, what, **kwargs):
    result = s.call(NAME, universe, columns, **kwargs)
    expect.true(
        isinstance(result, pd.DataFrame),
        f"`{what}` should return a DataFrame, but it returned {short(result)} ({type(result).__name__}).",
    )
    expect.true(
        list(result.columns) == list(columns),
        f"`{what}` should have one column per name in `columns`, in that order: {list(columns)}. "
        f"It has {list(result.columns)}.",
    )
    expect.true(
        list(result.index) == list(universe.index),
        f"`{what}` should keep the universe's index, in the universe's order. The first tickers should be "
        f"{short(list(universe.index)[:6])}, but they are {short(list(result.index)[:6])}. "
        "`groupby(...).transform` keeps the original order; `groupby(...).apply` may not.",
    )
    for column in columns:
        expect.true(
            result[column].dtype == np.float64,
            f"`{what}[{column!r}]` should be float64, but its dtype is {result[column].dtype}.",
        )
    return result


def compare(result, expected, what):
    for ticker, row in expected.items():
        for column, wanted in row.items():
            actual = float(result.at[ticker, column])
            cell = f"sector_zscores(...).loc[{ticker!r}, {column!r}]"
            if missing(wanted):
                expect.true(math.isnan(actual), f"`{cell}` should be NaN, but it is {actual!r}.")
            else:
                expect.true(not math.isnan(actual), f"`{cell}` should be {wanted!r}, but it is NaN.")
                expect.true(not math.isinf(actual), f"`{cell}` should be {wanted!r}, but it is {actual!r}.")
                expect.close(actual, wanted, tol=1e-9, what=cell)


# ---- the player's tests --------------------------------------------------------------------------------


def reference(universe, columns, limits=(0.05, 0.95)):
    values = universe[list(columns)].astype(float)
    clipped = values.clip(lower=values.quantile(limits[0]), upper=values.quantile(limits[1]), axis=1)
    groups = clipped.groupby(universe["sector"])
    spread = groups.transform("std")
    return ((clipped - groups.transform("mean")) / spread).where(spread > 0)


def against_whole_universe(universe, columns, limits=(0.05, 0.95)):
    values = universe[list(columns)].astype(float)
    clipped = values.clip(lower=values.quantile(limits[0]), upper=values.quantile(limits[1]), axis=1)
    return (clipped - clipped.mean()) / clipped.std()


def not_winsorised(universe, columns, limits=(0.05, 0.95)):
    values = universe[list(columns)].astype(float)
    groups = values.groupby(universe["sector"])
    spread = groups.transform("std")
    return ((values - groups.transform("mean")) / spread).where(spread > 0)


def missing_as_zero(universe, columns, limits=(0.05, 0.95)):
    filled = universe.copy()
    filled[list(columns)] = filled[list(columns)].astype(float).fillna(0.0)
    return reference(filled, columns, limits)


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Make the player's tests safe to call directly (pytest's own outcomes become AssertionErrors)."""
    if not s.tests():
        raise NotRunnable(
            "I could not find any test functions. A test is a function whose name starts with `test_`, "
            "defined at the top level of your file."
        )
    for name, test in s.tests().items():
        if getattr(test, "_prepared", False):
            continue
        required = [
            parameter.name
            for parameter in inspect.signature(test).parameters.values()
            if parameter.default is inspect.Parameter.empty
            and parameter.kind in (parameter.POSITIONAL_ONLY, parameter.POSITIONAL_OR_KEYWORD, parameter.KEYWORD_ONLY)
        ]
        if required:
            raise NotRunnable(
                f"`{name}` takes the argument `{required[0]}`. Each test is called directly with no arguments, "
                "so fixtures and parametrised tests cannot be used: write one plain function per case."
            )

        def prepared(test=test):
            try:
                return test()
            except (pytest.fail.Exception, pytest.skip.Exception) as outcome:
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def catches(s, faulty, fault):
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The check on your tests passing says why.") from None
    reliable = {name for name, passed, _ in s.run_tests({NAME: reference}) if passed}
    if not reliable:
        raise CheckFailed("None of your tests passes against a correct `sector_zscores`, so none can tell it from a faulty one.")
    caught = [name for name, passed, _ in s.run_tests({NAME: faulty}) if not passed and name in reliable]
    if not caught:
        raise CheckFailed(
            f"Every test of yours that passes against a correct `sector_zscores` also passes against a version "
            f"that {fault}. No test notices."
        )


WINSORISE = (
    "Winsorise first, across the whole universe: each column's bounds are its own `limits[0]` and "
    "`limits[1]` quantiles over every defined value in the universe, whatever the sector. Then standardise "
    "within sectors. `DataFrame.quantile` gives each column's quantile and `clip(lower, upper, axis=1)` "
    "applies each column's bounds."
)


# ---- checks ------------------------------------------------------------------------------------------


@check(
    "On the real universe: one column per metric, the universe's index, values as specified",
    concept="ds.pandas_groupby",
    feedback="Two steps, in this order: clip each column between its quantiles over the whole universe, then "
    "standardise within each sector with the sector's mean and sample standard deviation. The other "
    "checks test each step on a universe small enough to follow by hand.",
)
def real_universe_scores(s):
    universe = real_universe()
    columns = ["pe", "roe", "ev_ebitda"]
    result = zscores_of(s, universe, columns, 'sector_zscores(universe, ["pe", "roe", "ev_ebitda"])')
    compare(result, expected_zscores(universe, columns), "z")


@check(
    "Each company is measured against its own sector",
    concept="ds.pandas_groupby",
    feedback="The mean and the standard deviation come from the company's own sector, not from the whole "
    "universe, and the standard deviation is the sample one (`ddof=1`, pandas' default): for 20, 30 and 40 it "
    "is 10, so the z-scores are -1, 0 and 1. `groupby(\"sector\")` with `transform(\"mean\")` and "
    "`transform(\"std\")` gives each row its own sector's figures, lined up with the original rows.",
)
def within_sector(s):
    universe = small_universe(
        [
            ("AAA", "Technology", 20.0, 0.10),
            ("BBB", "Utilities", 10.0, 0.06),
            ("CCC", "Technology", 30.0, 0.15),
            ("DDD", "Utilities", 20.0, 0.08),
            ("EEE", "Technology", 40.0, 0.20),
            ("FFF", "Utilities", 30.0, 0.07),
        ]
    )
    what = 'sector_zscores(universe, ["pe", "roe"], limits=(0.0, 1.0))'
    result = zscores_of(s, universe, ["pe", "roe"], what, limits=(0.0, 1.0))
    compare(result, expected_zscores(universe, ["pe", "roe"], (0.0, 1.0)), "z")


@check(
    "An extreme multiple is winsorised at the universe's quantiles before it is standardised",
    category="numerical",
    concept="ds.winsorisation",
    feedback=WINSORISE,
)
def winsorised_first(s):
    rows = []
    levels = {"Energy": 6.0, "Healthcare": 15.0, "Technology": 24.0}
    for sector, level in levels.items():
        for step in range(7):
            rows.append((f"{sector[:2].upper()}{step}", sector, level + 1.5 * step, 0.05 + 0.01 * step))
    rows[-1] = (rows[-1][0], "Technology", 2_400.0, 0.11)  # a P/E of 2,400: earnings that almost vanished
    universe = small_universe(rows)
    result = zscores_of(s, universe, ["pe"], 'sector_zscores(universe, ["pe"])')
    compare(result, expected_zscores(universe, ["pe"]), "z")


@check(
    "An undefined value stays undefined and takes no part in the quantiles, means or spreads",
    category="edge",
    concept="ds.missing_data",
    feedback="NaN means unmeasured. It must come out as NaN, and it must not move anyone else's z-score: "
    "pandas' quantile, mean and std skip NaN, but filling it first (with 0 or anything else) feeds an "
    "invented number into every statistic of its sector.",
)
def undefined_stays_undefined(s):
    universe = small_universe(
        [
            ("ALD", "Technology", 18.0, 0.13),
            ("HLD", "Technology", NAN, -0.17),
            ("QLN", "Technology", 30.1, 0.21),
            ("BWS", "Technology", 33.1, 0.27),
            ("ELB", "Healthcare", NAN, -0.07),
            ("FNM", "Healthcare", 14.2, 0.14),
            ("LKD", "Healthcare", 17.1, 0.08),
            ("WRH", "Healthcare", 21.1, 0.09),
        ]
    )
    what = 'sector_zscores(universe, ["pe", "roe"], limits=(0.1, 0.9))'
    result = zscores_of(s, universe, ["pe", "roe"], what, limits=(0.1, 0.9))
    compare(result, expected_zscores(universe, ["pe", "roe"], (0.1, 0.9)), "z")


@check(
    "The universe it is given is left exactly as it was",
    category="quality",
    concept="ds.pandas_groupby",
    feedback="Build new frames rather than writing into `universe`: clipping or filling it in place changes "
    "the multiples every later screen reads.",
)
def no_mutation(s):
    universe = real_universe().sample(frac=1.0, random_state=11)
    before = universe.copy(deep=True)
    try:
        s.fn(NAME)(universe, ["pe", "pb", "fcf_yield"])
    except Exception as exc:
        raise CheckFailed(f"`sector_zscores(universe, [\"pe\", \"pb\", \"fcf_yield\"])` raised {type(exc).__name__}: {exc}") from None
    try:
        pd.testing.assert_frame_equal(universe, before)
    except AssertionError:
        raise CheckFailed(
            "`sector_zscores` changed the universe it was given. Callers do not expect their data to be "
            "modified: compute on a copy, or build new frames."
        ) from None


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="ds.winsorisation",
    feedback="A hidden universe has sectors whose own extremes differ from the universe's, and asks for "
    "limits other than the default. " + WINSORISE,
)
def universe_wide_bounds(s):
    rows = [
        ("A1", "Energy", 4.0, 0.02), ("A2", "Energy", 5.0, 0.03), ("A3", "Energy", 6.5, 0.05), ("A4", "Energy", 9.0, 0.30),
        ("B1", "Technology", 22.0, 0.08), ("B2", "Technology", 29.0, 0.12), ("B3", "Technology", 35.0, 0.18),
        ("B4", "Technology", 61.0, 0.22), ("B5", "Technology", 140.0, 0.25),
        ("C1", "Utilities", 11.0, 0.05), ("C2", "Utilities", 12.5, 0.06), ("C3", "Utilities", 14.0, 0.07),
    ]
    universe = small_universe(rows)
    result = zscores_of(s, universe, ["pe", "roe"], "sector_zscores(...)", limits=(0.2, 0.8))
    compare(result, expected_zscores(universe, ["pe", "roe"], (0.2, 0.8)), "z")
    result = zscores_of(s, universe, ["roe"], "sector_zscores(...)")
    compare(result, expected_zscores(universe, ["roe"]), "z")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.missing_data",
    feedback="A hidden universe has a sector with a single company, a sector whose values are all equal "
    "(including values such as 0.1 that binary floats cannot store exactly), and a sector where every "
    "value is undefined. None of them has a spread to measure against, so their z-scores are NaN: never "
    "an infinity, never an error. Watch the equal values: their standard deviation is exactly zero, but "
    "their mean can be off in the last digit, so (x - mean) / 0 becomes an infinity. Decide 'no spread' "
    "from the standard deviation itself.",
)
def no_spread(s):
    universe = small_universe(
        [
            ("SOLO", "Energy", 9.0, 0.10),
            ("EQ1", "Utilities", 8.0, 0.1),
            ("EQ2", "Utilities", 8.0, 0.1),
            ("EQ3", "Utilities", 8.0, 0.1),
            ("NA1", "Healthcare", NAN, NAN),
            ("NA2", "Healthcare", NAN, NAN),
            ("OK1", "Technology", 20.0, 0.12),
            ("OK2", "Technology", 25.0, 0.18),
            ("OK3", "Technology", 31.0, 0.25),
        ]
    )
    result = zscores_of(s, universe, ["pe", "roe"], "sector_zscores(...)", limits=(0.0, 1.0))
    values = result.to_numpy(dtype=float)
    expect.true(not np.isinf(values).any(), "The result contains an infinity.")
    compare(result, expected_zscores(universe, ["pe", "roe"], (0.0, 1.0)), "z")


@check(
    "Your tests pass against a correct sector_zscores",
    concept="se.unit_tests",
    feedback="Every test must hold for a correct implementation. Work each expected value out by hand on "
    "a universe small enough to check on paper, use `limits=(0.0, 1.0)` where clipping is not the point, "
    "and compare floats with `pytest.approx`.",
)
def tests_sound(s):
    prepare(s)
    failed = [(name, message) for name, passed, message in s.run_tests({NAME: reference}) if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(
            f"`{name}` fails against a correct `sector_zscores` ({message}). A test that fails on correct code "
            "asserts something that is not true."
        )


@check(
    "Your tests notice z-scores taken against the whole universe instead of each sector",
    concept="se.unit_tests",
    feedback="Use two sectors at different levels with the same shape, such as P/Es of 20, 30, 40 and of "
    "10, 20, 30. Within each sector the z-scores are -1, 0 and 1; against the whole universe they are not.",
)
def tests_catch_universe_wide(s):
    catches(s, against_whole_universe, "standardises against the whole universe instead of each sector")


@check(
    "Your tests notice a missing winsorisation, and undefined values counted as zero",
    concept="se.unit_tests",
    feedback="Two separate tests. For winsorisation, use enough companies that the bound is a value you "
    "know (with 21 values the 95th percentile is the second highest), or assert a property: making the "
    "extreme value more extreme must not change any z-score. For undefined values, put a NaN in a sector "
    "and assert that it comes back NaN and that the others are what they would be without it.",
)
def tests_catch_winsorising_and_missing(s):
    catches(s, not_winsorised, "never winsorises, so one extreme multiple drags every z-score in its sector")
    catches(s, missing_as_zero, "fills undefined values with zero before computing anything")
