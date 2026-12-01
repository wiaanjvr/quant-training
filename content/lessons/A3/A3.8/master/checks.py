import inspect

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect

NAMES = ["load_closes", "adjust_splits", "fill_gaps", "quarter_returns", "quarterly_report"]

# ---- the pipeline as the docstrings describe it, and broken versions of each step ---------------------


def load_closes(feed):
    return feed.pivot(index="date", columns="ticker", values="close").sort_index()


def adjusting(column="effective_date", copy=True, compare="before"):
    def adjust_splits(closes, splits):
        adjusted = closes.copy() if copy else closes
        for ticker, day, ratio in zip(splits["ticker"], splits[column], splits["ratio"]):
            if ticker in adjusted.columns:
                before = adjusted.index <= day if compare == "on_or_before" else adjusted.index < day
                adjusted.loc[before, ticker] = adjusted.loc[before, ticker] / ratio
        return adjusted

    return adjust_splits


def filling(unlimited=False):
    def fill_gaps(closes, limit=2):
        return closes.ffill() if unlimited else closes.ffill(limit=limit)

    return fill_gaps


def quartering(kind="correct"):
    def quarter_returns(closes):
        if kind == "from_first_close":
            return closes.resample("QE").last() / closes.resample("QE").first() - 1
        if kind == "labelled_at_start":
            last = closes.resample("QS").last()
            return last / last.shift(1) - 1
        last = closes.resample("QE").last()
        result = last / last.shift(1) - 1
        return result.iloc[1:] if kind == "drops_first_quarter" else result

    return quarter_returns


def reporting(ns):
    """quarterly_report built from whatever versions of the steps are in the player's namespace."""

    def quarterly_report(closes, splits):
        return ns["quarter_returns"](ns["fill_gaps"](ns["adjust_splits"](closes, splits)))

    return quarterly_report


def correct_set(s):
    return {
        "load_closes": load_closes,
        "adjust_splits": adjusting(),
        "fill_gaps": filling(),
        "quarter_returns": quartering(),
        "quarterly_report": reporting(s.ns),
    }


# ---- running the player's tests ------------------------------------------------------------------------


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Refuse tests that need arguments, and turn pytest's own failure signals into AssertionErrors."""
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
                f"`{name}` takes the argument `{required[0]}`. Each test is called directly with no arguments: "
                "build the table it needs inside the test, or in a helper function that the test calls."
            )

        def prepared(test=test):
            try:
                return test()
            except Exception:
                raise
            except BaseException as outcome:  # pytest.fail and pytest.skip are not Exceptions
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def reliable(s):
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The check on your tests says why.") from None
    return {name for name, passed, _ in s.run_tests(correct_set(s)) if passed}


def catches(s, swaps, fault):
    """With one or more steps replaced by broken versions, a trusted test must fail."""
    trusted = reliable(s)
    versions = correct_set(s)
    versions.update(swaps)
    noticed = [name for name, passed, _ in s.run_tests(versions) if not passed and name in trusted]
    if not noticed:
        raise CheckFailed(f"Every test of yours that passes on correct code also passes on a version that {fault}. No test notices.")



def tidy(message):
    """A pandas assertion message without its long index line, short enough to read."""
    lines = [line for line in str(message).strip().splitlines() if line.strip() and not line.startswith("[index]")]
    text = " ".join(line if len(line) < 160 else line[:157] + "..." for line in lines)
    return text[:500]


def first_difference(actual, expected):
    """Name the first cell that differs, when two tables have the same rows and columns; otherwise None."""
    if not (actual.index.equals(expected.index) and list(actual.columns) == list(expected.columns)):
        return None
    for column in expected.columns:
        for day, a, e in zip(expected.index, actual[column], expected[column]):
            both_missing = pd.isna(a) and pd.isna(e)
            if not both_missing and (pd.isna(a) or pd.isna(e) or abs(float(a) - float(e)) > 1e-9 * max(1.0, abs(float(e)))):
                show = lambda v: "missing" if pd.isna(v) else repr(round(float(v), 6))  # noqa: E731
                return f"{column} on {pd.Timestamp(day):%Y-%m-%d} should be {show(e)}, but it is {show(a)}"
    return None


def same_table(actual, expected, what):
    try:
        pd.testing.assert_frame_equal(actual, expected, check_freq=False)
    except AssertionError as error:
        where = first_difference(actual, expected)
        detail = where if where else f"pandas reports: {tidy(error)}"
        raise CheckFailed(f"`{what}` is not what the docstrings promise: {detail}.") from None


def call(s, name, *args):
    """Call one of the player's functions on our own objects (not copies), with readable failures."""
    try:
        return s.fn(name)(*args)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{name}(...)` raised {type(exc).__name__}: {exc}") from None


def feed_and_calendar():
    return (
        pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"]),
        pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"]),
    )


def expected_report(feed):
    """Computed directly from the definition, step by step."""
    closes = feed.pivot(index="date", columns="ticker", values="close").sort_index()
    closes.loc[closes.index < "2026-05-18", "NGB"] = closes.loc[closes.index < "2026-05-18", "NGB"] / 2
    ends = closes.ffill(limit=2).resample("QE").last()
    return ends / ends.shift(1) - 1


def hand_table(days, columns):
    return pd.DataFrame(columns, index=pd.DatetimeIndex(pd.to_datetime(days), name="date"), dtype="float64")


SPLIT = pd.DataFrame({"ticker": ["NGB"], "effective_date": pd.to_datetime(["2026-05-18"]), "ratio": [2.0]})

# ---- checks ---------------------------------------------------------------------------------------------


@check(
    "The corrected report runs on the feed and gives every quarter from the previous quarter's last close",
    concept="se.debugging",
    feedback="Read the KeyError from the bottom: the calendar has no column called `date`; its columns are "
    "`ticker`, `effective_date` and `ratio`. Then check `quarter_returns` on a few hand-made closes across two "
    "quarter ends: each quarter runs from the previous quarter's last close, so the first quarter in the data "
    "has no return. Quillon's third quarter should come out at -15.68%.",
)
def fixed_report(s):
    feed, splits = feed_and_calendar()
    closes = call(s, "load_closes", feed)
    report = call(s, "quarterly_report", closes, splits)
    expect.true(isinstance(report, pd.DataFrame), "`quarterly_report(closes, splits)` should return a DataFrame.")
    same_table(report, expected_report(feed), "quarterly_report(load_closes(feed), splits)")


@check(
    "Running the report twice on the same table gives the same answer and leaves the table as it was",
    category="edge",
    concept="py.functions",
    feedback="The docstring of `adjust_splits` promises a copy. Dividing the caller's table leaves halved "
    "prices behind for the next run, which halves them again. Start from `closes.copy()`.",
)
def fixed_state(s):
    feed, splits = feed_and_calendar()
    closes = load_closes(feed)
    before = closes.copy()
    first = call(s, "quarterly_report", closes, splits)
    second = call(s, "quarterly_report", closes, splits)
    same_table(closes, before, "the table of closes after quarterly_report(closes, splits)")
    same_table(second, first, "the second run of quarterly_report(closes, splits)")
    call(s, "adjust_splits", closes, splits)
    same_table(closes, before, "the table of closes after adjust_splits(closes, splits)")


@check(
    "Each corrected step keeps the promise in its docstring",
    concept="ds.pandas_dataframe",
    feedback="Each function has its own promise: closes in date order; only closes strictly before the "
    "effective date divided, and only for the share that split; gaps filled for at most `limit` days; one row "
    "per quarter, labelled with the quarter's last day, the first quarter missing. Correct the three defects "
    "and change nothing else.",
)
def fixed_steps(s):
    days = ["2026-03-30", "2026-03-31", "2026-05-15", "2026-05-18", "2026-05-19", "2026-05-20", "2026-05-21", "2026-06-30"]
    closes = hand_table(days, {"NGB": [420.0, 440.0, 418.0, 209.0, np.nan, np.nan, np.nan, 231.0], "JNF": [128.0, 130.0, 131.0, 132.0, 133.0, 134.0, 135.0, 136.0]})
    feed = pd.DataFrame({
        "date": pd.to_datetime([days[i] for i in (3, 0, 2, 1)] * 2),
        "ticker": ["NGB"] * 4 + ["JNF"] * 4,
        "close": [209.0, 420.0, 418.0, 440.0, 132.0, 128.0, 131.0, 130.0],
        "volume": [1] * 8,
    })
    same_table(call(s, "load_closes", feed.copy()), load_closes(feed), "load_closes on a feed delivered out of date order")
    adjusted = adjusting()(closes, SPLIT)
    same_table(call(s, "adjust_splits", closes.copy(), SPLIT), adjusted, "adjust_splits on a hand-made table")
    same_table(call(s, "fill_gaps", adjusted.copy()), filling()(adjusted), "fill_gaps on a gap of three days")
    filled = filling()(adjusted)
    same_table(call(s, "quarter_returns", filled.copy()), quartering()(filled), "quarter_returns on two quarters")


@check(
    "Your tests pass against correct code",
    concept="se.unit_tests",
    feedback="A test that fails on correct code asserts something the docstrings do not promise. Work the "
    "expected values out again by hand. Quarterly tables carry a frequency label from `resample`: compare them "
    "with `check_freq=False`. `pivot` names its axes `date` and `ticker`.",
)
def sound(s):
    prepare(s)
    failed = [(name, message) for name, passed, message in s.run_tests(correct_set(s)) if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(f"`{name}` fails against correct code ({tidy(message)}).")


@check(
    "A suite of at least six tests, comparing tables with the testing helpers",
    category="quality",
    concept="ds.testing_helpers",
    feedback="One test for each defect and one for each other promise, each on a table built by hand, and "
    "whole tables compared with `pd.testing.assert_frame_equal` so that dates, labels and missing values are "
    "checked along with the numbers.",
)
def enough_tests(s):
    count = len(s.tests())
    expect.true(count >= 6, f"I found {count} test function{'s' if count != 1 else ''}. Tobias asked for a suite: write at least six.")
    expect.true(
        s.uses_call("assert_frame_equal") or s.uses_call("assert_series_equal"),
        "None of your tests compares tables with `pd.testing.assert_frame_equal` or `assert_series_equal`.",
    )


@check(
    "Your tests catch the first defect: the calendar read by a column it does not have",
    concept="py.exceptions",
    feedback="Any test that runs `adjust_splits`, or the whole report, with a calendar shaped like the real one "
    "(`ticker`, `effective_date`, `ratio`) catches it: the broken version raises KeyError inside the test.",
)
def catches_first(s):
    catches(s, {"adjust_splits": adjusting(column="date")}, "reads the calendar's dates from a column called `date`")


@check(
    "Your tests catch the second defect: the caller's table divided in place",
    concept="se.debugging",
    feedback="Keep a `.copy()` of the closes, run `adjust_splits` (or the whole report) on them, and compare the "
    "original with the copy. Or run the report twice on the same table and compare the two answers. Either "
    "needs a split in the calendar, or there is nothing to divide.",
)
def catches_second(s):
    catches(s, {"adjust_splits": adjusting(copy=False)}, "divides the closes of the table it was given instead of a copy")


@check(
    "Your tests catch the third defect: each quarter measured from its own first close",
    concept="se.unit_tests",
    feedback="Build closes across at least two quarter ends, with a move between the last day of one quarter "
    "and the first day of the next, and work the returns out by hand from quarter-end to quarter-end. Expect "
    "the first quarter to be missing.",
)
def catches_third(s):
    catches(s, {"quarter_returns": quartering("from_first_close")}, "divides each quarter's last close by its own first close")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="se.unit_tests",
    feedback="Hidden broken versions break two promises of the adjustment and filling steps that the symptoms "
    "never mentioned: one also divides the close on the effective date, and one fills gaps of any length. Tests "
    "of each step's own promise catch them: a split whose effective date has a close of its own, expected "
    "unchanged; and a gap longer than the limit, expected to stay missing beyond it.",
)
def hidden_steps(s):
    catches(s, {"adjust_splits": adjusting(compare="on_or_before")}, "also divides the close on the effective date")
    catches(s, {"fill_gaps": filling(unlimited=True)}, "fills gaps of any length")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="ds.testing_helpers",
    feedback="Hidden broken versions of `quarter_returns` keep every number right but break the shape of the "
    "table: one drops the first quarter instead of leaving it missing, and one labels each quarter with its "
    "first day instead of its last. Compare whole tables, index included, with `assert_frame_equal` "
    "(`check_freq=False`), not just the numbers you expect.",
)
def hidden_shape(s):
    catches(s, {"quarter_returns": quartering("drops_first_quarter")}, "drops the first quarter instead of leaving it missing")
    catches(s, {"quarter_returns": quartering("labelled_at_start")}, "labels each quarter with its first day")
