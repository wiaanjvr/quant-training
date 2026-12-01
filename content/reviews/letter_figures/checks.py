from qcheck import CheckFailed, check, expect, short

THREE_LAYERS = (
    "`formatted(spec)` is called first, with the setting, and must return a decorator. The decorator "
    "takes the function and returns a wrapper; the wrapper takes the call and returns the text."
)


def total_return(start_value, end_value, income=0.0):
    """Total return over the period, as a decimal."""
    return (end_value + income - start_value) / start_value


def dividend_yield(dividend, price):
    """Dividend yield as a decimal, or None when the company pays no dividend."""
    if dividend == 0:
        return None
    return dividend / price


def as_text(s, spec, function):
    """Apply the player's formatted(spec) to a function defined by the check."""
    factory = s.fn("formatted")
    try:
        decorator = factory(spec)
    except Exception as exc:  # noqa: BLE001 - the player's code may raise anything
        raise CheckFailed(f"`formatted({spec!r})` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        callable(decorator),
        f"`formatted({spec!r})` should return a decorator, but it returned {short(decorator)}. " + THREE_LAYERS,
    )
    try:
        wrapped = decorator(function)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"`formatted({spec!r})({function.__name__})` raised {type(exc).__name__}: {exc}. " + THREE_LAYERS,
            raised=type(exc).__name__,
        ) from None
    expect.true(
        callable(wrapped),
        f"`formatted({spec!r})({function.__name__})` should return a function, but it returned "
        f"{short(wrapped)}. " + THREE_LAYERS,
    )
    return wrapped


def call(what, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


@check(
    "A decimal return becomes a percentage with two places",
    concept="py.decorators",
    feedback="The wrapper calls the function with the arguments it was given and returns "
    "`format(result, spec)`: text, built from the number the function returned.",
)
def percent(s):
    text = as_text(s, ".2%", total_return)
    what = 'formatted(".2%")(total_return)(100.0, 104.35, 3.0)'
    expect.equal(call(what, text, 100.0, 104.35, 3.0), "7.35%", what=what)
    what = 'formatted(".2%")(total_return)(200.0, 190.0)'
    expect.equal(call(what, text, 200.0, 190.0), "-5.00%", what=what)


@check(
    "Any format specification works, and keyword arguments pass through",
    concept="py.decorators",
    feedback="Format with the `spec` that was passed to `formatted`, which the wrapper remembers by "
    "closure, and not with one written into the wrapper. Accept `**kwargs` as well as `*args` and pass "
    "both on. Two versions built with different specs must each keep their own.",
)
def other_specs(s):
    def portfolio_value(shares, price):
        """Market value of a position, in the currency of `price`."""
        return shares * price

    percent_text = as_text(s, ".2%", total_return)
    two_places = as_text(s, ".2f", total_return)
    what = 'formatted(".2f")(total_return)(100.0, 104.35, 3.0)'
    expect.equal(call(what, two_places, 100.0, 104.35, 3.0), "0.07", what=what)
    what = 'formatted(".2%")(total_return)(100.0, 104.35, 3.0), after a ".2f" version was built'
    expect.equal(call(what, percent_text, 100.0, 104.35, 3.0), "7.35%", what=what)
    one_place = as_text(s, ".1%", total_return)
    what = 'formatted(".1%")(total_return)(100.0, 104.35, income=3.0)'
    expect.equal(call(what, one_place, 100.0, 104.35, income=3.0), "7.3%", what=what)
    text = as_text(s, ",.0f", portfolio_value)
    what = 'formatted(",.0f")(portfolio_value)(price=82.3, shares=15000)'
    expect.equal(call(what, text, price=82.3, shares=15_000), "1,234,500", what=what)


@check(
    'A missing figure becomes "n/a"',
    category="edge",
    concept="py.decorators",
    feedback='`format(None, ".2%")` raises TypeError. Test the result for `None` before formatting it, '
    'and return `"n/a"`. A yield of zero is a figure, not a missing one, so test for `None` exactly.',
)
def missing_figure(s):
    text = as_text(s, ".2%", dividend_yield)
    what = 'formatted(".2%")(dividend_yield)(0.0, 84.2)'
    expect.equal(call(what, text, 0.0, 84.2), "n/a", what=what)
    what = 'formatted(".2%")(dividend_yield)(2.1, 84.0)'
    expect.equal(call(what, text, 2.1, 84.0), "2.50%", what=what)
    what = 'formatted(".2%")(total_return)(100.0, 100.0)'
    expect.equal(call(what, as_text(s, ".2%", total_return), 100.0, 100.0), "0.00%", what=what)


@check(
    "The decorated function keeps its name and docstring",
    concept="py.functools_wraps",
    feedback="Put `@functools.wraps(func)` on the line above `def wrapper`. Without it the function is "
    "called `wrapper`, and a template that looks it up by name finds nothing.",
)
def identity(s):
    text = as_text(s, ".2%", total_return)
    expect.equal(text.__name__, "total_return", what='formatted(".2%")(total_return).__name__')
    expect.equal(text.__doc__, "Total return over the period, as a decimal.", what='formatted(".2%")(total_return).__doc__')


@check(
    "The original function is untouched, and its exceptions are not hidden",
    category="edge",
    concept="py.decorators",
    feedback="The wrapper calls the original and formats what comes back; it does not alter the "
    "original, and it does not catch what the original raises. A division by zero in the calculation "
    "should still arrive as a division by zero.",
)
def original_and_exceptions(s):
    text = as_text(s, ".2%", total_return)
    expect.close(total_return(100.0, 104.35, 3.0), 0.0735, tol=1e-12, what="total_return(100.0, 104.35, 3.0), the undecorated function")
    expect.raises(
        ZeroDivisionError, text, 0.0, 104.35,
        what='formatted(".2%")(total_return)(0.0, 104.35)',
    )
