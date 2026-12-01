import inspect

import numpy as np
import pandas as pd
from qcheck import CheckFailed, check, expect

# ---- the functions under test, and broken versions of them ----------------------------------------------


def adjust(compare="before", divide=True, every_share=False, copy=True):
    """Build a version of adjust_for_split. With no arguments it is the firm's correct function."""

    def adjust_for_split(closes, ticker, split_date, ratio):
        adjusted = closes.copy() if copy else closes
        day = pd.Timestamp(split_date)
        rows = {
            "before": adjusted.index < day,
            "on_or_before": adjusted.index <= day,
            "on_or_after": adjusted.index >= day,
            "none": np.zeros(len(adjusted), dtype=bool),
        }[compare]
        columns = list(adjusted.columns) if every_share else [ticker]
        for column in columns:
            adjusted.loc[rows, column] = adjusted.loc[rows, column] / ratio if divide else adjusted.loc[rows, column] * ratio
        return adjusted

    return adjust_for_split


def returns(kind="correct"):
    """Build a version of daily_returns. With no arguments it is the firm's correct function."""

    def daily_returns(closes):
        if kind == "next_day":
            return closes.shift(-1) / closes - 1
        result = closes / closes.shift(1) - 1
        if kind == "first_row_zero":
            return result.fillna(0.0)
        if kind == "percent":
            return result * 100
        return result

    return daily_returns


CORRECT = {"adjust_for_split": adjust(), "daily_returns": returns()}

# ---- running the player's tests ------------------------------------------------------------------------


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Make the player's tests safe to call directly: refuse tests that need arguments, and turn pytest's own
    failure signals (which are not ordinary exceptions) into AssertionErrors."""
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
            except AssertionError:
                raise
            except Exception:
                raise
            except BaseException as outcome:  # pytest.fail and pytest.skip are not Exceptions
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared



def tidy(message):
    """A pandas assertion message without its long index line, short enough to read."""
    lines = [line for line in str(message).strip().splitlines() if line.strip() and not line.startswith("[index]")]
    text = " ".join(line if len(line) < 160 else line[:157] + "..." for line in lines)
    return text[:500]


FREQ_HINT = (
    " A message such as (None, <BusinessDay>) means the two indexes carry different frequency labels although "
    "their dates agree: build the expected table on the same `DAYS`, or pass `check_freq=False`."
)


def reliable(s):
    """The player's tests that pass against the correct functions."""
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The first check says why.") from None
    return {name for name, passed, _ in s.run_tests(dict(CORRECT)) if passed}


def catches(s, name, faulty, fault):
    """A fault is caught when a test that passes on the correct functions fails on the faulty one."""
    trusted = reliable(s)
    swapped = dict(CORRECT)
    swapped[name] = faulty
    noticed = [test for test, passed, _ in s.run_tests(swapped) if not passed and test in trusted]
    if not noticed:
        raise CheckFailed(
            f"Every test of yours that passes on the firm's functions also passes on a version of `{name}` that "
            f"{fault}. No test notices."
        )


# ---- checks ---------------------------------------------------------------------------------------------


@check(
    "Your tests pass against the firm's two functions",
    concept="py.float_precision",
    feedback="A test that fails on correct code asserts something untrue. Work the expected value out again by "
    "hand from the docstring, and compare floats and tables with the testing helpers rather than `==`: NaN "
    "never equals NaN, and 1.07 - 1 is not exactly 0.07.",
)
def sound(s):
    prepare(s)
    outcomes = s.run_tests(dict(CORRECT))
    failed = [(name, message) for name, passed, message in outcomes if not passed]
    if failed:
        name, message = failed[0]
        extra = FREQ_HINT if "BusinessDay" in message or "freq" in message.lower() else ""
        raise CheckFailed(
            f"`{name}` fails against the firm's functions, which are correct ({tidy(message)})."
            + extra
        )


@check(
    "At least five tests, comparing tables and arrays with the testing helpers",
    category="quality",
    concept="ds.testing_helpers",
    feedback="One behaviour per test, so that a failure names what broke. Compare tables with "
    "`pd.testing.assert_frame_equal` (or `assert_series_equal`) and arrays with `np.testing.assert_allclose`: "
    "they compare within a tolerance, match missing values, and say exactly what differs.",
)
def enough_tests(s):
    count = len(s.tests())
    expect.true(count >= 5, f"I found {count} test function{'s' if count != 1 else ''}. Tobias asked for five.")
    helpers = [name for name in ("assert_frame_equal", "assert_series_equal", "assert_allclose") if s.uses_call(name)]
    expect.true(
        "assert_frame_equal" in helpers or "assert_series_equal" in helpers,
        "None of your tests calls `pd.testing.assert_frame_equal` or `assert_series_equal`.",
    )
    expect.true("assert_allclose" in helpers, "None of your tests calls `np.testing.assert_allclose`.")


@check(
    "Your tests notice returns computed on unadjusted prices",
    concept="se.unit_tests",
    feedback="This is the Northgate fault. Only a table with a split in it, and expected closes worked out by "
    "hand, can tell adjusted prices from unadjusted ones; a test with no split cannot see it.",
)
def catches_unadjusted(s):
    catches(s, "adjust_for_split", adjust(compare="none"), "ignores the split altogether")
    catches(s, "adjust_for_split", adjust(divide=False), "multiplies the earlier closes by the ratio instead of dividing")


@check(
    "Your tests notice a return measured against the next day instead of the previous one",
    concept="se.unit_tests",
    feedback="An off-by-one in `shift` moves every return to the wrong row: `shift(-1)` looks a day ahead. A "
    "hand-made table with known returns on known dates, compared whole with `assert_frame_equal`, catches it at "
    "once; so does checking that the first row is missing.",
)
def catches_next_day(s):
    catches(s, "daily_returns", returns("next_day"), "divides each close into the next day's close, `shift(-1)`")


@check(
    "Your tests notice a first row filled with 0 instead of left missing",
    category="edge",
    concept="se.assertions",
    feedback="The first day has no previous close, so it has no return: NaN, not 0.0. A zero claims the share "
    "was flat that day, and it drags every average towards zero. A plain sanity check does the job: "
    "`assert result.iloc[0].isna().all()`.",
)
def catches_first_row_zero(s):
    catches(s, "daily_returns", returns("first_row_zero"), "fills the missing first row with 0.0")


@check(
    "Your tests notice percentages where decimals belong",
    category="numerical",
    concept="se.unit_tests",
    feedback="Assert specific values, worked out by hand, such as 0.10 for a rise from 100 to 110. A test of "
    "the sign or the type of a return cannot see a factor of 100.",
)
def catches_percent(s):
    catches(s, "daily_returns", returns("percent"), "returns percentages (10.0) instead of decimals (0.10)")


@check(
    "Your tests notice the split date itself being adjusted, or the wrong side of it",
    category="edge",
    concept="se.unit_tests",
    feedback="Test the boundary: the close on the split date is already in post-split shares and must not "
    "change. A table whose split falls on a day with a close, with that close in the expected table "
    "unchanged, tells `<` from `<=` and from `>=`.",
)
def catches_boundary(s):
    catches(s, "adjust_for_split", adjust(compare="on_or_before"), "also divides the close on the split date")
    catches(s, "adjust_for_split", adjust(compare="on_or_after"), "divides the closes on and after the split date")


@check(
    "Your tests notice every share being adjusted, not just the one that split",
    concept="ds.pandas_dataframe",
    feedback="Put a second share in the table, one that does not split, and expect its closes to come back "
    "unchanged. A table with only the splitting share cannot see this fault.",
)
def catches_every_share(s):
    catches(s, "adjust_for_split", adjust(every_share=True), "divides the earlier closes of every share in the table")


@check(
    "Your tests notice the caller's table being modified",
    category="edge",
    concept="py.functions",
    feedback="Keep a `.copy()` of the table before the call and compare the original with the copy afterwards. "
    "A function that writes into the caller's table gives a different answer the second time it runs, which "
    "is one of the hardest faults to find later.",
)
def catches_in_place(s):
    catches(s, "adjust_for_split", adjust(copy=False), "writes the adjustment into the table it was given")


@check(
    "adjust_for_split and daily_returns are still the firm's functions",
    concept="se.unit_tests",
    feedback="The tests describe the functions, not the other way round. Restore the two functions to the "
    "versions you were given.",
)
def functions_unchanged(s):
    days = pd.to_datetime(["2026-05-13", "2026-05-14", "2026-05-15", "2026-05-18", "2026-05-19"])
    closes = pd.DataFrame({"NGB": [438.0, 442.0, 437.14, 218.2, 217.47], "JNF": [130.0, np.nan, 131.0, 129.5, 128.0]}, index=days)
    try:
        adjusted = s.fn("adjust_for_split")(closes.copy(), "NGB", "2026-05-18", 2.0)
        result = s.fn("daily_returns")(adjusted)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"The functions raised {type(exc).__name__}: {exc}") from None
    expected = CORRECT["daily_returns"](CORRECT["adjust_for_split"](closes.copy(), "NGB", "2026-05-18", 2.0))
    try:
        pd.testing.assert_frame_equal(result, expected)
    except AssertionError as error:
        raise CheckFailed(f"The two functions no longer give the firm's answers: {tidy(error)}") from None
