import copy
import inspect

import pytest
from qcheck import CheckFailed, check, expect

NAME = "total_return_index"
TOBIAS_TEST = "test_dividend_on_the_final_day_is_counted"


# ---- the specification, and broken versions of it --------------------------------------------------------


def validate(prices, dividends, zero_price_ok=False, lengths_checked=True):
    if not prices:
        raise ValueError("prices is empty")
    if lengths_checked and len(prices) != len(dividends):
        raise ValueError("prices and dividends must be the same length")
    if min(prices) < 0 or (min(prices) == 0 and not zero_price_ok):
        raise ValueError("every price must be greater than zero")
    if dividends and min(dividends) < 0:
        raise ValueError("a dividend cannot be negative")


def reference(prices, dividends, base=100.0):
    """The function the docstring describes."""
    validate(prices, dividends)
    index = [float(base)]
    for day in range(1, len(prices)):
        index.append(index[-1] * (prices[day] + dividends[day]) / prices[day - 1])
    return index


def previous_day_dividend(prices, dividends, base=100.0):
    """Defect 1 as planted: each day uses the dividend of the day before."""
    validate(prices, dividends)
    index = [float(base)]
    for day in range(1, len(prices)):
        index.append(index[-1] * (prices[day] + dividends[day - 1]) / prices[day - 1])
    return index


def zero_price_accepted(prices, dividends, base=100.0):
    """Defect 2 as planted: only negative prices are refused."""
    validate(prices, dividends, zero_price_ok=True)
    index = [float(base)]
    for day in range(1, len(prices)):
        index.append(index[-1] * (prices[day] + dividends[day]) / prices[day - 1])
    return index


def consumes_inputs(prices, dividends, base=100.0):
    result = reference(prices, dividends, base)
    prices.clear()
    dividends.clear()
    return result


def ignores_base(prices, dividends, base=100.0):
    return reference(prices, dividends, 100.0)


def accepts_any_lengths(prices, dividends, base=100.0):
    shared = min(len(prices), len(dividends))
    if prices and shared == 0:
        return [float(base)]
    return reference(prices[:shared], dividends[:shared], base)


def divides_by_first_price(prices, dividends, base=100.0):
    """Right for two days; on longer series it forgets every dividend but the current day's."""
    validate(prices, dividends)
    return [float(base)] + [base * (prices[day] + dividends[day]) / prices[0] for day in range(1, len(prices))]


def counts_first_dividend(prices, dividends, base=100.0):
    validate(prices, dividends)
    index = [float(base) * (prices[0] + dividends[0]) / prices[0]]
    for day in range(1, len(prices)):
        index.append(index[-1] * (prices[day] + dividends[day]) / prices[day - 1])
    return index


def rounds_each_day(prices, dividends, base=100.0):
    validate(prices, dividends)
    index = [float(base)]
    for day in range(1, len(prices)):
        index.append(round(index[-1] * (prices[day] + dividends[day]) / prices[day - 1], 2))
    return index


# ---- calling the player's function -----------------------------------------------------------------------


def index_of(s, prices, dividends, **kwargs):
    """Call the player's function on copies and compare with the specification."""
    extra = "".join(f", {key}={value!r}" for key, value in kwargs.items())
    label = f"{NAME}({prices!r}, {dividends!r}{extra})"
    function = s.fn(NAME)
    try:
        actual = function(list(prices), list(dividends), **kwargs)
    except Exception as exc:
        raise CheckFailed(f"`{label}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.seq_close(actual, reference(prices, dividends, **kwargs), tol=1e-9, what=label)
    return actual


def refused(s, prices, dividends):
    expect.raises(ValueError, s.fn(NAME), list(prices), list(dividends), what=f"{NAME}({prices!r}, {dividends!r})")


# ---- running the player's tests --------------------------------------------------------------------------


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


def noticed_by(s, faulty):
    """Names of the tests that pass on the specification and fail on a faulty version."""
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The check that runs them against your own function says why.") from None
    reliable = {name for name, passed, _ in s.run_tests({NAME: reference}) if passed}
    return [name for name, passed, _ in s.run_tests({NAME: faulty}) if not passed and name in reliable]


def catches(s, faulty, fault):
    if not noticed_by(s, faulty):
        raise CheckFailed(f"Every test of yours that passes on a correct function also passes on a version that {fault}. No test notices.")


# ---- the corrected function ------------------------------------------------------------------------------


@check(
    "The Lindqvist case is right: a dividend paid on the final day is counted",
    concept="se.test_design",
    feedback="Work Tobias's failing case through the loop by hand. The docstring says which day's dividend "
    "belongs to which day's growth; compare that with the index the code uses.",
)
def final_day_dividend(s):
    index_of(s, [50.0, 52.0], [0.0, 1.0])
    index_of(s, [50.0, 52.0, 51.0], [0.0, 1.0, 0.0])
    index_of(s, [80.0, 78.0, 81.0, 84.0], [0.0, 0.0, 0.0, 2.5])


@check(
    "A price of zero is refused with ValueError",
    category="edge",
    concept="py.exceptions",
    feedback="The docstring refuses any price that is not greater than zero. Read the comparison in the "
    "validation against those words: which prices does it actually refuse?",
)
def zero_price_refused(s):
    refused(s, [50.0, 0.0, 52.0], [0.0, 0.0, 0.0])
    refused(s, [50.0, 0.0], [0.0, 0.0])
    refused(s, [0.0], [0.0])
    refused(s, [50.0, -1.0], [0.0, 0.0])


@check(
    "Every other promise in the docstring still holds",
    concept="se.test_design",
    feedback="The docstring is the full list of promises, and a correction must keep all of them: a "
    "single price, the `base` argument, the first day's dividend, the lists left unchanged, and each "
    "kind of input that is refused.",
)
def contract_holds(s):
    index_of(s, [42.0], [0.5])
    index_of(s, [40.0, 44.0, 33.0], [0.0, 0.0, 0.0])
    index_of(s, [50.0, 55.0], [0.0, 0.0], base=1.0)
    index_of(s, [50.0, 55.0], [2.0, 0.0])
    refused(s, [], [])
    refused(s, [50.0, 52.0], [0.0])
    refused(s, [50.0], [0.0, 1.0])
    refused(s, [50.0, 52.0], [0.0, -1.0])
    prices, dividends = [50.0, 52.0, 51.0], [0.0, 1.0, 0.0]
    result = s.expect_no_mutation(NAME, prices, dividends)
    expect.true(result is not prices and result is not dividends, f"`{NAME}` should return a new list, not one of the lists it was given.")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="se.test_design",
    feedback="A hidden case runs your corrected function on longer series with several dividends, on a "
    "base other than 100, and on prices whose ratios are not round numbers. Each day's value is the "
    "previous day's value multiplied by that day's own price plus dividend over the previous day's "
    "price, unrounded, and the lists passed in are not changed.",
)
def corrected_hidden(s):
    cases = [
        ([31.4, 30.9, 32.2, 32.2, 29.8, 33.1], [0.0, 0.42, 0.0, 0.0, 0.42, 0.0], {}),
        ([7.0, 9.0, 11.0], [0.3, 0.0, 0.3], {"base": 1.0}),
        ([120.0, 118.5, 121.25, 119.0], [1.5, 0.0, 0.0, 1.5], {"base": 2500.0}),
        ([3.0, 4.0, 5.0, 3.5], [0.0, 0.1, 0.1, 0.1], {}),
    ]
    function = s.fn(NAME)
    for prices, dividends, kwargs in cases:
        given = (list(prices), list(dividends))
        try:
            actual = function(*given, **kwargs)
        except Exception as exc:
            raise CheckFailed("The function raised an error.", raised=type(exc).__name__) from None
        expect.seq_close(actual, reference(prices, dividends, **kwargs), tol=1e-9, what="the index")
        expect.true(given == (prices, dividends), "The lists passed in were changed.")


# ---- the suite -------------------------------------------------------------------------------------------


@check(
    "Your tests, and Tobias's, pass against your corrected function",
    concept="se.pytest",
    feedback="Every test must hold for a correct function. If one fails, either the function is not yet "
    "right or the test expects something the docstring does not promise: work its expected value out "
    "by hand. Tobias's test stays in the file as he wrote it.",
)
def suite_passes(s):
    prepare(s)
    expect.true(
        TOBIAS_TEST in s.tests(),
        f"`{TOBIAS_TEST}` is no longer in the file. A test that reproduced a real fault is the last one to delete.",
    )
    failing = [(name, message) for name, passed, message in s.run_tests() if not passed]
    if failing:
        name, message = failing[0]
        raise CheckFailed(f"`{name}` fails when it is run against your `{NAME}` as it stands ({message}).")
    wrong = [(name, message) for name, passed, message in s.run_tests({NAME: reference}) if not passed]
    if wrong:
        name, message = wrong[0]
        raise CheckFailed(f"`{name}` fails against a function that follows the docstring exactly ({message}).")
    expect.true(
        TOBIAS_TEST in noticed_by(s, previous_day_dividend),
        f"`{TOBIAS_TEST}` no longer fails on the defect it was written to reproduce. Restore it as Tobias wrote it.",
    )
    expect.true(len(s.tests()) >= 2, "Only Tobias's test is in the file. Add your own.")


@check(
    "Your tests notice a price of zero being accepted",
    category="edge",
    concept="py.exceptions",
    feedback="The second defect needs a test of its own, or it will come back. Call the function with a "
    "price of exactly `0.0` in the series, inside `with pytest.raises(ValueError):`.",
)
def catches_zero_price(s):
    catches(s, zero_price_accepted, "refuses negative prices but accepts a price of zero")


@check(
    "Your tests notice the function changing the lists it is given",
    concept="py.pure_functions",
    feedback="The docstring promises that the lists passed in are left unchanged. Keep copies of both "
    "before the call and assert afterwards that the originals still equal them.",
)
def catches_mutation(s):
    catches(s, consumes_inputs, "returns the right index but empties both of the lists it was given")


@check(
    "Your tests notice a wrong starting value, and lists of different lengths being accepted",
    concept="se.test_design",
    feedback="Every argument and every refusal in the docstring is a promise. A default that is never "
    "overridden in a test is never tested: pass a `base` other than 100. A refusal that is never "
    "provoked is never tested: pass lists of different lengths inside `pytest.raises(ValueError)`.",
)
def catches_base_and_lengths(s):
    catches(s, ignores_base, "starts every index at 100 whatever `base` is")
    catches(s, accepts_any_lengths, "quietly cuts the longer list to the length of the shorter instead of refusing them")


@check(
    "Hidden check",
    hidden=True,
    concept="se.test_design",
    feedback="Hidden broken versions agree with the docstring on a two-day series whose only dividend is "
    "on the last day. One goes wrong only on a series of three or more days in which a dividend is paid "
    "before the final day. Another goes wrong only when a dividend is paid on the very first day. "
    "Typical cases have to be long enough, and awkward enough, to use every term of the formula.",
)
def catches_hidden_structure(s):
    catches(s, divides_by_first_price, "is wrong on longer series")
    catches(s, counts_first_dividend, "counts the first day's dividend")


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="py.float_precision",
    feedback="A hidden broken version rounds each day's value to two decimal places. If every expected "
    "value in your suite is a round number, or your tolerance is generous, that is invisible. Include "
    "prices whose ratio does not come out even, such as 3 and 4, and compare with `pytest.approx` at its "
    "default tolerance.",
)
def catches_hidden_rounding(s):
    catches(s, rounds_each_day, "rounds each day's value")
