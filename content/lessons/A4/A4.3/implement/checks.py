import inspect

import pytest
from qcheck import CheckFailed, check, expect


# ---- the function under test, and broken versions of it ------------------------------------------------


def make(formula=None, start_ok=None, dividends_ok=None):
    """Build a version of total_return. With no arguments it is the firm's correct function."""

    def total_return(start_price, end_price, dividends=0.0):
        if not (start_ok(start_price) if start_ok else start_price > 0):
            raise ValueError("start_price must be positive")
        if not (dividends_ok(dividends) if dividends_ok else dividends >= 0):
            raise ValueError("dividends cannot be negative")
        if formula is not None:
            return formula(start_price, end_price, dividends)
        return (end_price + dividends) / start_price - 1

    return total_return


CORRECT = make()
IGNORES_DIVIDENDS = make(formula=lambda start, end, dividends: end / start - 1)
PERCENTAGE = make(formula=lambda start, end, dividends: ((end + dividends) / start - 1) * 100)
WRONG_BASE = make(formula=lambda start, end, dividends: (end + dividends - start) / end)
ROUNDS = make(formula=lambda start, end, dividends: round((end + dividends) / start - 1, 2))
ZERO_START_ACCEPTED = make(
    formula=lambda start, end, dividends: 0.0 if start == 0 else (end + dividends) / start - 1,
    start_ok=lambda start: start >= 0,
)
NEGATIVE_DIVIDEND_ACCEPTED = make(dividends_ok=lambda dividends: True)
ZERO_DIVIDEND_REFUSED = make(dividends_ok=lambda dividends: dividends > 0)


# ---- running the player's tests ------------------------------------------------------------------------


class NotRunnable(CheckFailed):
    """The player's tests cannot be called as they stand."""


def prepare(s):
    """Make the player's tests safe to call directly.

    `pytest.raises` and `pytest.fail` report a failure with an exception that is not a subclass of
    Exception. Convert it to an AssertionError, so that a failing test is recorded as a failing test.
    """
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
                f"`{name}` takes the argument `{required[0]}`. In this challenge each test is called "
                "directly with no arguments, so fixtures and parametrised tests cannot be used: write one "
                "plain function per case."
            )

        def prepared(test=test):
            try:
                return test()
            except (pytest.fail.Exception, pytest.skip.Exception) as outcome:
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def catches(s, faulty, fault):
    """A fault is caught when a test that passes on the function as given fails on the faulty version."""
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The first check says why.") from None
    reliable = {name for name, passed, _ in s.run_tests() if passed}
    noticed = [name for name, passed, _ in s.run_tests({"total_return": faulty}) if not passed and name in reliable]
    if not noticed:
        raise CheckFailed(
            f"Every test of yours that passes on the firm's function also passes on a version that {fault}. "
            "No test notices."
        )


SPECIFIC = (
    "Assert a specific expected value, worked out by hand, for a case in which this fault would change the "
    "answer. An assertion about the sign or the type of the result cannot see it."
)


@check(
    "Your tests pass against the firm's function",
    concept="se.pytest",
    feedback="Every test must hold for the function as it was given to you. If a failing test compares "
    "floats with a bare `==`, compare with `pytest.approx(expected)` instead; otherwise work the expected "
    "value out again by hand.",
)
def sound(s):
    prepare(s)
    s.expect_tests_pass()


@check(
    "There are at least four tests, one behaviour each",
    category="quality",
    concept="se.test_design",
    feedback="When a test fails, its name should say what broke. One large test that checks everything "
    "stops at its first failed assertion and hides the rest.",
)
def enough_tests(s):
    count = len(s.tests())
    expect.true(count >= 4, f"I found {count} test function{'s' if count != 1 else ''}. Tobias asked for at least four.")


@check("Your tests notice when dividends are left out", concept="se.test_design", feedback=SPECIFIC)
def catches_ignored_dividends(s):
    catches(s, IGNORES_DIVIDENDS, "leaves dividends out of the return, as Tuesday's change did")


@check("Your tests notice a percentage where a decimal belongs", concept="se.test_design", feedback=SPECIFIC)
def catches_percentage(s):
    catches(s, PERCENTAGE, "returns a percentage (7.0) instead of a decimal (0.07)")


@check(
    "Your tests notice a return measured against the ending price",
    concept="se.test_design",
    feedback="Use a case in which the price changes, and assert its exact value. When the starting and "
    "ending prices are equal, dividing by either gives the same answer.",
)
def catches_wrong_base(s):
    catches(s, WRONG_BASE, "divides by the ending price instead of the starting price")


@check(
    "Your tests notice a starting price of zero being accepted",
    category="edge",
    concept="py.exceptions",
    feedback="Test the boundary itself. A rule that says 'not positive' is most likely to be wrong at "
    "exactly zero, so call the function with a starting price of `0.0` inside `with pytest.raises(ValueError):`.",
)
def catches_zero_start(s):
    catches(s, ZERO_START_ACCEPTED, "refuses negative starting prices but accepts a starting price of zero")


@check(
    "Your tests notice a negative dividend being accepted",
    category="edge",
    concept="py.exceptions",
    feedback="Every refusal the docstring promises needs a test: `with pytest.raises(ValueError):` around "
    "a call that passes a negative dividend.",
)
def catches_negative_dividend(s):
    catches(s, NEGATIVE_DIVIDEND_ACCEPTED, "accepts a negative dividend")


@check(
    "Your tests notice a dividend of zero being refused",
    category="edge",
    concept="se.test_design",
    feedback="A boundary has a valid side as well. No dividend at all is an ordinary holding period: "
    "include a case with a dividend of exactly zero and assert its value.",
)
def catches_zero_dividend_refused(s):
    catches(s, ZERO_DIVIDEND_REFUSED, "raises ValueError when the dividend is exactly zero")


@check(
    "Your tests notice a result rounded to two decimal places",
    category="numerical",
    concept="py.float_precision",
    feedback="If every expected value in your tests is a round number, rounding is invisible. Include a "
    "case whose answer needs more decimal places, such as a rise from 3 to 4, and compare it with "
    "`pytest.approx` at its default tolerance, not a generous one.",
)
def catches_rounding(s):
    catches(s, ROUNDS, "rounds its result to two decimal places")


@check(
    "total_return is still the firm's function",
    concept="se.test_design",
    feedback="The tests are there to describe the function, not the other way round. Restore "
    "`total_return` to the version you were given.",
)
def function_unchanged(s):
    function = s.fn("total_return")
    cases = [(100.0, 104.0, 3.0), (80.0, 60.0, 0.0), (3.0, 4.0, 0.0), (37.5, 39.0, 2.25)]
    for start, end, dividends in cases:
        try:
            actual = function(start, end, dividends)
        except Exception as exc:
            raise CheckFailed(f"`total_return({start}, {end}, {dividends})` raised {type(exc).__name__}: {exc}") from None
        expect.close(actual, CORRECT(start, end, dividends), tol=1e-12, what=f"total_return({start}, {end}, {dividends})")
    for arguments in [(0.0, 104.0, 3.0), (-5.0, 104.0, 3.0), (100.0, 104.0, -3.0)]:
        expect.raises(ValueError, function, *arguments, what=f"total_return{arguments}")
