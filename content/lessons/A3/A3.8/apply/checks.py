import inspect

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect

# ---- the function under test, and broken versions of it -------------------------------------------------


def make(compare="before", fill_first=False, unlimited=False, extra=0, look_ahead=False, calendar=True, writes_feed=False):
    """Build a version of prepare_closes. With no arguments it is the correct function."""

    def prepare_closes(feed, splits, limit=2):
        if writes_feed:
            for ticker, day, ratio in zip(splits["ticker"], splits["effective_date"], splits["ratio"]):
                rows = (feed["ticker"] == ticker) & (feed["date"] < day)
                feed.loc[rows, "close"] = feed.loc[rows, "close"] / ratio
            return feed.pivot(index="date", columns="ticker", values="close").sort_index().ffill(limit=limit)
        closes = feed.pivot(index="date", columns="ticker", values="close").sort_index()

        def fill(table):
            filled = table.ffill() if unlimited else table.ffill(limit=limit + extra)
            return filled.bfill(limit=limit) if look_ahead else filled

        if fill_first:
            closes = fill(closes)
        if calendar:
            for ticker, day, ratio in zip(splits["ticker"], splits["effective_date"], splits["ratio"]):
                if ticker in closes.columns:
                    rows = closes.index <= day if compare == "on_or_before" else closes.index < day
                    closes.loc[rows, ticker] = closes.loc[rows, ticker] / ratio
        return closes if fill_first else fill(closes)

    return prepare_closes


CORRECT = make()

# ---- hand-made deliveries ---------------------------------------------------------------------------------

DAYS = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19", "2026-05-20"])
SPLITS = pd.DataFrame({"ticker": ["NGB"], "effective_date": pd.to_datetime(["2026-05-18"]), "ratio": [2.0]})


def long_feed(columns):
    rows = []
    for ticker, closes in columns.items():
        for day, close in zip(DAYS, closes):
            if close is not None:
                rows.append({"date": day, "ticker": ticker, "close": close, "volume": 1000})
    return pd.DataFrame(rows)


CASES = [
    ("a close on the split date", long_feed({"NGB": [400.0, 440.0, 418.0, 209.0, 211.09, 212.0], "JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0]})),
    ("a gap on the split date", long_feed({"NGB": [400.0, 440.0, 418.0, None, 211.09, 212.0], "JNF": [130.0, 131.0, 132.0, 133.0, 134.0, 135.0]})),
    ("gaps of every length", long_feed({"JNF": [np.nan, 131.0, None, np.nan, np.nan, 135.0], "QLN": [104.0, np.nan, None, 107.0, 108.0, 109.0], "NGB": [400.0, 440.0, 418.0, 209.0, 211.09, 212.0]})),
]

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
                "build the feed it needs inside the test, or in a helper function that the test calls."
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
        raise CheckFailed("Your tests cannot be run yet. The second check says why.") from None
    return {name for name, passed, _ in s.run_tests({"prepare_closes": CORRECT}) if passed}


def catches(s, faulty, fault):
    trusted = reliable(s)
    noticed = [name for name, passed, _ in s.run_tests({"prepare_closes": faulty}) if not passed and name in trusted]
    if not noticed:
        raise CheckFailed(
            f"Every test of yours that passes on the correct function also passes on a version that {fault}. "
            "No test notices."
        )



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
        raise CheckFailed(f"`{what}` is not what the docstring promises: {detail}.") from None


# ---- checks ---------------------------------------------------------------------------------------------


@check(
    "prepare_closes is fixed: a split-date close is left alone, and everything else still works",
    concept="se.debugging",
    feedback="The close on the effective date is already in post-split shares; only closes dated strictly "
    "before it belong to the old shares. Fix the comparison in the split loop and change nothing else: the "
    "order of the steps, the limit on the fill and the direction of the fill were already right.",
)
def fixed(s):
    feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
    splits = pd.read_csv("corporate_actions.csv", parse_dates=["effective_date"])
    result = s.call("prepare_closes", feed, splits)
    expect.true(isinstance(result, pd.DataFrame), "`prepare_closes(feed, splits)` should return a DataFrame.")
    same_table(result, CORRECT(feed, splits), "prepare_closes(feed, splits)")
    for label, case in CASES:
        same_table(s.call("prepare_closes", case, SPLITS), CORRECT(case, SPLITS), f"prepare_closes on {label}")


@check(
    "Your tests pass against the correct function",
    concept="se.unit_tests",
    feedback="A test that fails on correct code asserts something the docstring does not promise. Work the "
    "expected table out again by hand. If pandas complains about names, `pivot` names the axes `date` and "
    "`ticker`; if it complains about dtypes, the closes are floats.",
)
def sound(s):
    prepare(s)
    failed = [(name, message) for name, passed, message in s.run_tests({"prepare_closes": CORRECT}) if not passed]
    if failed:
        name, message = failed[0]
        raise CheckFailed(f"`{name}` fails against the correct function ({tidy(message)}).")


@check(
    "At least four tests, comparing tables with the testing helpers",
    category="quality",
    concept="ds.testing_helpers",
    feedback="One behaviour per test, and whole tables compared with `pd.testing.assert_frame_equal`, which "
    "checks the dates, the tickers and every value at once, and treats a missing value in the same place as a "
    "match.",
)
def enough_tests(s):
    count = len(s.tests())
    expect.true(count >= 4, f"I found {count} test function{'s' if count != 1 else ''}. Write at least four.")
    expect.true(
        s.uses_call("assert_frame_equal") or s.uses_call("assert_series_equal"),
        "None of your tests compares tables with `pd.testing.assert_frame_equal` or `assert_series_equal`.",
    )


@check(
    "Your tests notice Naledi's defect",
    concept="se.debugging",
    feedback="The regression test for this fault is a split whose effective date has a close of its own, with "
    "that close unchanged in the expected table. Without it, the fault you have just fixed could return "
    "unnoticed.",
)
def catches_planted(s):
    catches(s, make(compare="on_or_before"), "also divides the close on the split date, as Dev's did")


@check(
    "Your tests notice a forward fill across a split",
    concept="se.unit_tests",
    feedback="Fill first and adjust afterwards, and a gap on the split date is filled with the unadjusted "
    "close from the day before, twice the right price. Only a test with a gap on the split date itself can see "
    "it.",
)
def catches_fill_first(s):
    catches(s, make(fill_first=True), "fills the gaps before adjusting for splits")


@check(
    "Your tests notice the limit on the fill being ignored or overstepped",
    category="edge",
    concept="se.unit_tests",
    feedback="Make a gap longer than the limit, three days or more with the default of 2, and expect the days "
    "beyond the limit to stay missing. A gap of one day cannot tell a limit of 2 from no limit at all.",
)
def catches_limit(s):
    catches(s, make(unlimited=True), "fills every gap, however long")
    catches(s, make(extra=1), "fills one day more than the limit allows")


@check(
    "Your tests notice a close filled from a later one",
    category="edge",
    concept="se.unit_tests",
    feedback="A missing close may only be filled from an earlier one: filling from a later close uses a price "
    "nobody knew on that day. A feed whose first close is missing, expected to stay missing, catches it.",
)
def catches_look_ahead(s):
    catches(s, make(look_ahead=True), "fills a missing close from the next one when nothing came before it")


@check(
    "Your tests notice the calendar being ignored",
    concept="se.unit_tests",
    feedback="A test with a split in the calendar, and expected closes before the split divided by the ratio, "
    "is the test that would have stopped Northgate's -46.5%.",
)
def catches_unadjusted(s):
    catches(s, make(calendar=False), "ignores the corporate actions calendar")


@check(
    "Your tests notice the feed being modified",
    category="edge",
    concept="py.functions",
    feedback="Keep a `.copy()` of the feed and of the calendar, call `prepare_closes` on a feed that has a split "
    "to apply, and compare each original with its copy afterwards. A function that writes into its input gives "
    "a different answer the second time it runs.",
)
def catches_writes_feed(s):
    catches(s, make(writes_feed=True), "divides the pre-split closes in the feed it was given before pivoting")
