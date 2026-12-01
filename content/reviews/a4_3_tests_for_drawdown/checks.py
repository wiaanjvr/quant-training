import inspect

import pytest
from qcheck import CheckFailed, check, expect

NAME = "max_drawdown"


# ---- the function under test, and the shortcuts people take with it --------------------------------------


def running_drawdowns(prices):
    peak = prices[0]
    for price in prices:
        peak = max(peak, price)
        yield price / peak - 1


def reference(prices):
    if not prices:
        raise ValueError("prices is empty")
    return min(0.0, min(running_drawdowns(prices)))


def from_first_price(prices):
    if not prices:
        raise ValueError("prices is empty")
    return min(0.0, min(price / prices[0] - 1 for price in prices))


def highest_and_lowest(prices):
    if not prices:
        raise ValueError("prices is empty")
    return min(0.0, min(prices) / max(prices) - 1)


def last_price_only(prices):
    if not prices:
        raise ValueError("prices is empty")
    return min(0.0, prices[-1] / max(prices) - 1)


def positive_size(prices):
    return abs(reference(prices))


def nothing_when_no_fall(prices):
    worst = reference(prices)
    return worst if worst < 0 else None


def accepts_empty(prices):
    return reference(prices) if prices else 0.0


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
                f"`{name}` takes the argument `{required[0]}`. Each test here is called directly with no "
                "arguments, so fixtures and parametrised tests cannot be used: write one plain function per case."
            )

        def prepared(test=test):
            try:
                return test()
            except (pytest.fail.Exception, pytest.skip.Exception) as outcome:
                raise AssertionError(str(outcome) or type(outcome).__name__) from None

        prepared._prepared = True
        s.ns[name] = prepared


def catches(s, faulty, fault):
    """A shortcut is caught when a test that passes on the correct function fails on it."""
    try:
        prepare(s)
    except NotRunnable:
        raise CheckFailed("Your tests cannot be run yet. The first check says why.") from None
    reliable = {name for name, passed, _ in s.run_tests({NAME: reference}) if passed}
    if not [name for name, passed, _ in s.run_tests({NAME: faulty}) if not passed and name in reliable]:
        raise CheckFailed(f"Every test of yours that passes on the firm's function also passes on a version that {fault}. No test notices.")


@check(
    "Your tests pass against the firm's function",
    concept="se.pytest",
    feedback="Every test must hold for `max_drawdown` as it was given to you. Work the expected value "
    "out by hand from the running peak, and compare floats with `pytest.approx`.",
)
def sound(s):
    prepare(s)
    s.expect_tests_pass()
    function = s.fn(NAME)
    for prices in ([100.0, 125.0, 100.0, 130.0], [100.0, 80.0, 120.0], [50.0, 55.0, 61.0], [42.0]):
        try:
            actual = function(list(prices))
        except Exception as exc:
            raise CheckFailed(f"`{NAME}({prices})` raised {type(exc).__name__}: {exc}. Leave the firm's function as it was.") from None
        expect.close(actual, reference(prices), tol=1e-12, what=f"{NAME}({prices})")


@check(
    "Your tests notice a fall measured from the first price",
    concept="se.test_design",
    feedback="Use a path that climbs above where it started before it falls. Measured from the first "
    "price, a round trip back to the start looks like no fall at all.",
)
def catches_first_price(s):
    catches(s, from_first_price, "measures every fall from the first price instead of from the running peak")


@check(
    "Your tests notice the lowest price being paired with a high that came after it",
    concept="se.test_design",
    feedback="Order matters: a trough counts only against a peak that came before it. Use a path whose "
    "lowest price comes before its highest, or one that makes a new high after its fall.",
)
def catches_any_order(s):
    catches(s, highest_and_lowest, "divides the lowest price by the highest, whatever order they came in")


@check(
    "Your tests notice only the latest price being compared with the peak",
    concept="se.test_design",
    feedback="The maximum drawdown is the worst fall on the way, not the fall that is left at the end. "
    "Use a path that recovers to a new high after its trough.",
)
def catches_last_price(s):
    catches(s, last_price_only, "reports how far the last price is below the peak, not the worst fall along the way")


@check(
    "Your tests notice a drawdown returned as a positive number",
    concept="se.test_design",
    feedback="Assert the exact value, sign included. The firm's convention is a negative decimal.",
)
def catches_sign(s):
    catches(s, positive_size, "returns the size of the fall as a positive number")


@check(
    "Your tests notice the two edge cases: a series that never falls, and no prices at all",
    category="edge",
    concept="se.test_design",
    feedback="The docstring makes two promises about the edges: exactly 0.0 when the prices never fall, "
    "and `ValueError` when there are none. Each needs a test of its own.",
)
def catches_edges(s):
    catches(s, nothing_when_no_fall, "returns None instead of 0.0 when the prices never fall")
    catches(s, accepts_empty, "returns 0.0 for an empty list instead of raising ValueError")
