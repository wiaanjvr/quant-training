import time

from qcheck import CheckFailed, check, expect, short

WRAPPER = (
    "A decorator defines an inner `wrapper(*args, **kwargs)`, and returns that wrapper without calling "
    "it. The wrapper calls `func(*args, **kwargs)` and returns whatever comes back."
)
WRAPS = (
    "Put `@functools.wraps(func)` on the line above `def wrapper`. It copies the original function's "
    "name and docstring on to the wrapper, which is also what lets the next decorator in a stack see "
    "the real name."
)


def records(s, name):
    """The player's AUDIT_LOG or TIMINGS, read afresh."""
    found = s.var(name)
    expect.true(isinstance(found, list), f"`{name}` should still be the list the starter defined, but it is {short(found)}.")
    return found


def reset(s):
    records(s, "AUDIT_LOG").clear()
    records(s, "TIMINGS").clear()


def decorate(s, name, function):
    """Apply one of the player's decorators to a function defined by the check."""
    decorator = s.fn(name)
    try:
        wrapped = decorator(function)
    except Exception as exc:  # noqa: BLE001 - the player's decorator may raise anything
        raise CheckFailed(
            f"Applying `@{name}` to a function raised {type(exc).__name__}: {exc}", raised=type(exc).__name__
        ) from None
    expect.true(
        callable(wrapped),
        f"`@{name}` should replace a function with a wrapper that can be called, but `{name}(func)` "
        f"returned {short(wrapped)}. A decorator must return the wrapper it defines.",
    )
    return wrapped


def call(what, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def position_value(shares, price=1.0):
    """Market value of a position, in the currency of `price`."""
    return shares * price


def weight(value, total):
    """Position value as a decimal fraction of the portfolio total."""
    return value / total


def audit_entry(s, index, name, args, kwargs, what):
    log = records(s, "AUDIT_LOG")
    expect.true(len(log) > index, f"After {what}, `AUDIT_LOG` should have at least {index + 1} entries, but it has {len(log)}.")
    entry = log[index]
    expect.true(
        isinstance(entry, dict) and set(entry) == {"function", "args", "kwargs"},
        f'Each `AUDIT_LOG` entry should be a dict with the keys "function", "args" and "kwargs", but one is {short(entry)}.',
    )
    expect.equal(entry["function"], name, what=f'AUDIT_LOG[{index}]["function"] after {what}')
    expect.is_type(entry["args"], tuple, what=f'AUDIT_LOG[{index}]["args"]')
    expect.equal(entry["args"], args, what=f'AUDIT_LOG[{index}]["args"] after {what}')
    expect.is_type(entry["kwargs"], dict, what=f'AUDIT_LOG[{index}]["kwargs"]')
    expect.equal(entry["kwargs"], kwargs, what=f'AUDIT_LOG[{index}]["kwargs"] after {what}')


def timing_entry(s, index, name, what):
    timings = records(s, "TIMINGS")
    expect.true(len(timings) > index, f"After {what}, `TIMINGS` should have at least {index + 1} entries, but it has {len(timings)}.")
    entry = timings[index]
    expect.true(
        isinstance(entry, tuple) and len(entry) == 2,
        f"Each `TIMINGS` entry should be a tuple `(name, seconds)`, but one is {short(entry)}.",
    )
    expect.equal(entry[0], name, what=f"TIMINGS[{index}][0] after {what}")
    expect.is_type(entry[1], float, what=f"TIMINGS[{index}][1]")
    expect.true(entry[1] >= 0, f"`TIMINGS[{index}][1]` should be an elapsed time in seconds, but it is {entry[1]!r}.")
    return entry[1]


@check("audited: arguments go in and the result comes out unchanged", concept="py.decorators", feedback=WRAPPER)
def audited_transparent(s):
    reset(s)
    wrapped = decorate(s, "audited", position_value)
    result = call("position_value(1500, price=84.2)", wrapped, 1500, price=84.2)
    expect.close(result, 126_300.0, tol=1e-6, what="position_value(1500, price=84.2), decorated with @audited")
    result = call("position_value(10, 2.5)", wrapped, 10, 2.5)
    expect.close(result, 25.0, tol=1e-9, what="position_value(10, 2.5), decorated with @audited")


@check("audited: every call is recorded with its name, args and kwargs", concept="py.decorators")
def audited_records(s):
    reset(s)
    wrapped = decorate(s, "audited", position_value)
    call("position_value(1500, price=84.2)", wrapped, 1500, price=84.2)
    call("position_value(10, 2.5)", wrapped, 10, 2.5)
    expect.equal(len(records(s, "AUDIT_LOG")), 2, what="len(AUDIT_LOG) after two calls")
    audit_entry(s, 0, "position_value", (1500,), {"price": 84.2}, "position_value(1500, price=84.2)")
    audit_entry(s, 1, "position_value", (10, 2.5), {}, "position_value(10, 2.5)")


@check("timed: the result comes back and (name, seconds) is recorded", concept="py.decorators", feedback=WRAPPER)
def timed_records(s):
    reset(s)
    wrapped = decorate(s, "timed", weight)
    result = call("weight(25.0, total=100.0)", wrapped, 25.0, total=100.0)
    expect.close(result, 0.25, tol=1e-12, what="weight(25.0, total=100.0), decorated with @timed")
    expect.equal(len(records(s, "TIMINGS")), 1, what="len(TIMINGS) after one call")
    timing_entry(s, 0, "weight", "weight(25.0, total=100.0)")

    def slow_valuation():
        """A valuation that takes about a twentieth of a second."""
        time.sleep(0.05)
        return 1.0

    slow = decorate(s, "timed", slow_valuation)
    call("slow_valuation()", slow)
    seconds = timing_entry(s, 1, "slow_valuation", "slow_valuation()")
    expect.true(
        0.04 <= seconds <= 1.0,
        f"A call that sleeps for 0.05 seconds was timed at {seconds:.4f} seconds. Take one "
        "`time.perf_counter()` reading before the call and one after, and record the difference.",
    )


@check("The decorated function keeps its name and docstring", concept="py.functools_wraps", feedback=WRAPS)
def names_survive(s):
    for name in ("audited", "timed"):
        wrapped = decorate(s, name, position_value)
        expect.equal(wrapped.__name__, "position_value", what=f"position_value.__name__ after @{name}")
        expect.equal(
            wrapped.__doc__, "Market value of a position, in the currency of `price`.",
            what=f"position_value.__doc__ after @{name}",
        )


@check(
    "audited: an exception reaches the caller, and the attempt is on the log",
    category="edge",
    concept="py.decorators",
    feedback="Do not catch the exception in the wrapper. Append the record first, then call the function: "
    "if it raises, the exception passes straight through and the record is already written.",
)
def audited_failure(s):
    reset(s)
    wrapped = decorate(s, "audited", weight)
    expect.raises(ZeroDivisionError, wrapped, 25.0, 0.0, what="weight(25.0, 0.0), decorated with @audited")
    expect.equal(len(records(s, "AUDIT_LOG")), 1, what="len(AUDIT_LOG) after one failed call")
    audit_entry(s, 0, "weight", (25.0, 0.0), {}, "weight(25.0, 0.0)")


@check(
    "timed: a call that raises is still timed, and still raises",
    category="edge",
    concept="py.decorators",
    feedback="Code after `result = func(...)` never runs if the function raises. A `finally` block runs "
    "after a return and after an exception alike, and then lets the exception continue to the caller.",
)
def timed_failure(s):
    reset(s)
    wrapped = decorate(s, "timed", weight)
    expect.raises(ZeroDivisionError, wrapped, 25.0, 0.0, what="weight(25.0, 0.0), decorated with @timed")
    expect.equal(len(records(s, "TIMINGS")), 1, what="len(TIMINGS) after one failed call")
    timing_entry(s, 0, "weight", "weight(25.0, 0.0)")


@check(
    "The two decorators stack in either order under the function's real name",
    concept="py.functools_wraps",
    feedback="In a stack, the outer decorator is handed the inner decorator's wrapper. It records the "
    "real name only if the inner wrapper carries it. " + WRAPS,
)
def stacked(s):
    for outer, inner in (("timed", "audited"), ("audited", "timed")):
        reset(s)
        wrapped = decorate(s, outer, decorate(s, inner, position_value))
        what = f"position_value(200, price=3.5), with @{outer} above @{inner}"
        call(what, wrapped, 200, price=3.5)
        expect.equal(wrapped.__name__, "position_value", what=f"position_value.__name__ with @{outer} above @{inner}")
        expect.equal(len(records(s, "AUDIT_LOG")), 1, what=f"len(AUDIT_LOG) after {what}")
        expect.equal(len(records(s, "TIMINGS")), 1, what=f"len(TIMINGS) after {what}")
        audit_entry(s, 0, "position_value", (200,), {"price": 3.5}, what)
        timing_entry(s, 0, "position_value", what)


@check(
    "Decorating a function does not call it or record anything",
    category="edge",
    concept="py.decorators",
    feedback="The decorator's own body runs once, when the function is defined. Recording, timing and "
    "calling `func` all belong inside the wrapper, which runs on every call.",
)
def decorating_is_not_calling(s):
    reset(s)
    calls = []

    def revalue(amount):
        """Record that a revaluation ran."""
        calls.append(amount)
        return amount

    wrapped = decorate(s, "timed", decorate(s, "audited", revalue))
    expect.equal(len(calls), 0, what="the number of times the function ran while it was being decorated")
    expect.equal(len(records(s, "AUDIT_LOG")), 0, what="len(AUDIT_LOG) before the decorated function is called")
    expect.equal(len(records(s, "TIMINGS")), 0, what="len(TIMINGS) before the decorated function is called")
    call("revalue(5.0)", wrapped, 5.0)
    expect.equal(calls, [5.0], what="the calls the function received after one decorated call")


@check(
    "Each wrapper remembers its own function",
    concept="py.closures",
    feedback="Every use of the decorator must create a new wrapper that closes over that one `func`. "
    "If the function is kept anywhere shared, such as a module-level variable, the last function "
    "decorated answers for all of them.",
)
def own_function(s):
    reset(s)
    value_of = decorate(s, "audited", position_value)
    share_of = decorate(s, "audited", weight)
    call("position_value(4, 2.5)", value_of, 4, 2.5)
    call("weight(1.0, 4.0)", share_of, 1.0, 4.0)
    call("position_value(3, 3.0)", value_of, 3, 3.0)
    names = [entry.get("function") if isinstance(entry, dict) else entry for entry in records(s, "AUDIT_LOG")]
    expect.equal(
        names, ["position_value", "weight", "position_value"],
        what="the function names in AUDIT_LOG after calling position_value, weight, position_value",
    )


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.decorators",
    feedback="A hidden case decorates functions that take no arguments, that are called with keyword "
    "arguments only, and that legitimately return None, zero or an empty list. The wrapper must hand "
    "back exactly what the function returned, whatever it is, and record an empty tuple or an empty "
    "dict when there are no arguments of that kind. It also stacks both decorators on a function that "
    "raises: one entry in each list, under the function's real name, and the original exception.",
)
def unusual_functions(s):
    reset(s)

    def run_date():
        return None

    def cash_drag(cash=0.0, total=1.0):
        return cash / total

    def breaches(limits):
        return [limit for limit in limits if limit < 0]

    def lookup(book, ticker):
        return book[ticker]

    both = decorate(s, "timed", decorate(s, "audited", run_date))
    expect.true(call("the function", both) is None, "A function that returns None should still return None once decorated.")
    audit_entry(s, 0, "run_date", (), {}, "the call")
    timing_entry(s, 0, "run_date", "the call")

    drag = decorate(s, "audited", decorate(s, "timed", cash_drag))
    result = call("the function", drag, total=250.0, cash=0.0)
    expect.true(result == 0.0 and isinstance(result, float), f"A result of 0.0 came back as {short(result)}.")
    audit_entry(s, 1, "cash_drag", (), {"total": 250.0, "cash": 0.0}, "the call")

    none_found = decorate(s, "timed", breaches)
    result = call("the function", none_found, (0.1, 0.2))
    expect.true(result == [] and isinstance(result, list), f"An empty list came back as {short(result)}.")

    reset(s)
    failing = decorate(s, "timed", decorate(s, "audited", lookup))
    expect.raises(KeyError, failing, {"FNM": 14.2}, "SLP", what="the function")
    expect.equal(len(records(s, "AUDIT_LOG")), 1, what="the number of audit entries")
    expect.equal(len(records(s, "TIMINGS")), 1, what="the number of timings")
    timing_entry(s, 0, "lookup", "the call")
