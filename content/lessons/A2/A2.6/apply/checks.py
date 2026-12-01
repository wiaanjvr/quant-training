from qcheck import CheckFailed, check, expect, short

WRAPS = (
    "Put `@functools.wraps(func)` on every wrapper. In a stack, each layer is handed the wrapper from "
    "the layer below, and `func.__name__` is the real name only if that wrapper carries it."
)

WEIGHT_MESSAGE = "weight must be a decimal between 0 and 1"
PRICE_MESSAGE = "price must be positive"
ORDER_MESSAGE = "an order cannot be negative"


def weight_ok(weight, price, portfolio_value):
    return 0 <= weight <= 1


def price_ok(weight, price, portfolio_value):
    return price > 0


def not_negative(shares):
    return shares >= 0


def fresh_target_shares(calls=None):
    """A new, undecorated sizing function. `calls` collects the arguments of every call that reaches it."""

    def target_shares(weight, price, portfolio_value):
        """Whole shares that make a position `weight` (a decimal) of the portfolio."""
        if calls is not None:
            calls.append((weight, price, portfolio_value))
        return int(weight * portfolio_value / price)

    return target_shares


def guard(s, name, condition, message, function):
    """Build a decorator with the player's factory and apply it to `function`."""
    factory = s.fn(name)
    layers = (
        f"The call `{name}(check, message)` should only build and return a decorator, and the decorator "
        "should only build and return a wrapper. Nothing is tested until the wrapper is called."
    )
    try:
        decorator = factory(condition, message)
    except Exception as exc:  # noqa: BLE001 - the player's code may raise anything
        raise CheckFailed(f"`{name}(check, message)` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None
    expect.true(
        callable(decorator),
        f"`{name}(check, message)` should return a decorator, but it returned {short(decorator)}. {layers}",
    )
    try:
        wrapped = decorator(function)
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(
            f"Applying `@{name}(check, message)` to a function raised {type(exc).__name__}: {exc}. {layers}",
            raised=type(exc).__name__,
        ) from None
    expect.true(
        callable(wrapped),
        f"The decorator returned by `{name}(check, message)` should return a wrapper function, but it "
        f"returned {short(wrapped)}. {layers}",
    )
    return wrapped


def call(what, function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except CheckFailed:
        raise
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"`{what}` raised {type(exc).__name__}: {exc}", raised=type(exc).__name__) from None


def refusal(what, function, *args, **kwargs):
    """The message of the ValueError that a refused call must raise."""
    return str(expect.raises(ValueError, function, *args, what=what, **kwargs))


def names_function(message, name, expected_text, what):
    expect.true(
        name in message,
        f"The ValueError from `{what}` should name the function `{name}`, but its message is {message!r}.",
    )
    expect.true(
        expected_text in message,
        f"The ValueError from `{what}` should contain the message {expected_text!r}, but its message is {message!r}.",
    )


@check(
    "A call that meets its precondition runs as before",
    concept="py.decorators",
    feedback="`precondition(check, message)` takes the settings and returns a decorator; the decorator "
    "takes the function and returns a wrapper; the wrapper takes the call. When the condition holds, "
    "the wrapper passes the arguments on and returns the function's own result.",
)
def valid_call(s):
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, fresh_target_shares())
    result = call("target_shares(0.05, 84.2, 2400000.0)", guarded, 0.05, 84.2, 2_400_000.0)
    expect.equal(result, 1425, what="target_shares(0.05, 84.2, 2400000.0), guarded by a precondition on the weight")


@check(
    "A failed precondition raises ValueError and the function does not run",
    concept="py.decorators",
    feedback="Test the condition inside the wrapper, before calling the function. If it is false, "
    "`raise ValueError(...)` with a message built from `func.__name__` and `message`.",
)
def refused_call(s):
    calls = []
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, fresh_target_shares(calls))
    what = "target_shares(5, 84.2, 2400000.0), guarded by a precondition on the weight"
    message = refusal(what, guarded, 5, 84.2, 2_400_000.0)
    names_function(message, "target_shares", WEIGHT_MESSAGE, what)
    expect.equal(calls, [], what="the calls that reached the function body after a refused call")


@check(
    "The check receives keyword arguments exactly as the call supplied them",
    concept="py.decorators",
    feedback="Pass the call on to the check in the same form it arrived: `check(*args, **kwargs)`.",
)
def keyword_arguments(s):
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, fresh_target_shares())
    what = "target_shares(weight=0.1, portfolio_value=500000.0, price=40.0)"
    result = call(what, guarded, weight=0.1, portfolio_value=500_000.0, price=40.0)
    expect.equal(result, 1250, what=what)
    what = "target_shares(1.2, portfolio_value=500000.0, price=40.0)"
    refusal(what, guarded, 1.2, portfolio_value=500_000.0, price=40.0)
    what = "target_shares(0.05, price=84.2, portfolio_value=2400000.0)"
    expect.equal(call(what, guarded, 0.05, price=84.2, portfolio_value=2_400_000.0), 1425, what=what)


@check(
    "A postcondition returns a good result unchanged and refuses a bad one",
    concept="py.decorators",
    feedback="A postcondition's wrapper calls the function first and keeps the result. It then calls "
    "`check(result)`: if that is false it raises ValueError, otherwise it returns the result itself.",
)
def postcondition_result(s):
    calls = []
    guarded = guard(s, "postcondition", not_negative, ORDER_MESSAGE, fresh_target_shares(calls))
    result = call("target_shares(0.05, 84.2, 2400000.0)", guarded, 0.05, 84.2, 2_400_000.0)
    expect.equal(result, 1425, what="target_shares(0.05, 84.2, 2400000.0), guarded by a postcondition")
    what = "target_shares(-0.05, 84.2, 2400000.0), guarded by a postcondition that the order is not negative"
    message = refusal(what, guarded, -0.05, 84.2, 2_400_000.0)
    names_function(message, "target_shares", ORDER_MESSAGE, what)
    expect.equal(len(calls), 2, what="the number of calls that reached the function body (a postcondition tests the result, so the function must run)")


@check(
    "Stacked conditions are tested from the top down",
    concept="py.decorators",
    feedback="The decorator written highest is applied last, so its wrapper is outermost and runs "
    "first. If it refuses, the layers beneath it are never reached.",
)
def stack_order(s):
    inner = guard(s, "precondition", price_ok, PRICE_MESSAGE, fresh_target_shares())
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, inner)
    what = "target_shares(5, -1.0, 2400000.0), where both conditions fail and the weight condition is on top"
    message = refusal(what, guarded, 5, -1.0, 2_400_000.0)
    expect.true(
        WEIGHT_MESSAGE in message and PRICE_MESSAGE not in message,
        f"`{what}` should report the top condition, {WEIGHT_MESSAGE!r}, but its message is {message!r}.",
    )
    what = "target_shares(0.05, -1.0, 2400000.0), where only the price condition fails"
    message = refusal(what, guarded, 0.05, -1.0, 2_400_000.0)
    expect.true(PRICE_MESSAGE in message, f"`{what}` should report {PRICE_MESSAGE!r}, but its message is {message!r}.")


@check("The name and docstring survive three layers, and every message uses the real name", concept="py.functools_wraps", feedback=WRAPS)
def identity_through_stack(s):
    layer_one = guard(s, "postcondition", not_negative, ORDER_MESSAGE, fresh_target_shares())
    layer_two = guard(s, "precondition", price_ok, PRICE_MESSAGE, layer_one)
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, layer_two)
    expect.equal(guarded.__name__, "target_shares", what="target_shares.__name__ under three conditions")
    expect.equal(
        guarded.__doc__, "Whole shares that make a position `weight` (a decimal) of the portfolio.",
        what="target_shares.__doc__ under three conditions",
    )
    what = "target_shares(5, 84.2, 2400000.0), refused by the top condition of three"
    message = refusal(what, guarded, 5, 84.2, 2_400_000.0)
    names_function(message, "target_shares", WEIGHT_MESSAGE, what)


@check(
    "An exception from the function itself is not caught or converted",
    category="edge",
    concept="py.decorators",
    feedback="The wrappers need no `try`. An exception raised by the function passes up through every "
    "layer by itself; catching it and raising ValueError instead would hide what went wrong.",
)
def own_exceptions_pass(s):
    layer_one = guard(s, "postcondition", not_negative, ORDER_MESSAGE, fresh_target_shares())
    guarded = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, layer_one)
    expect.raises(
        ZeroDivisionError, guarded, 0.05, 0.0, 2_400_000.0,
        what="target_shares(0.05, 0.0, 2400000.0), with no condition on the price",
    )


@check(
    "Every use of a condition keeps its own check, message and function",
    category="edge",
    concept="py.closures",
    feedback="`check` and `message` belong to one call of `precondition`, and `func` to one use of the "
    "decorator it returned. Keep each in the closure of the layer that received it, never in a "
    "module-level variable, or the last one defined answers for all of them.",
)
def independent_conditions(s):
    def trim_shares(weight, price, portfolio_value):
        """Whole shares to sell to bring a position down to `weight`."""
        return int(weight * portfolio_value / price)

    sizing = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, fresh_target_shares())
    trimming = guard(s, "precondition", price_ok, PRICE_MESSAGE, trim_shares)
    what = "target_shares(5, 84.2, 2400000.0), after a second function was given a different precondition"
    message = refusal(what, sizing, 5, 84.2, 2_400_000.0)
    names_function(message, "target_shares", WEIGHT_MESSAGE, what)
    what = "trim_shares(5, -1.0, 2400000.0), whose only condition is on the price"
    message = refusal(what, trimming, 5, -1.0, 2_400_000.0)
    names_function(message, "trim_shares", PRICE_MESSAGE, what)
    result = call("trim_shares(5, 10.0, 100.0)", trimming, 5, 10.0, 100.0)
    expect.equal(result, 50, what="trim_shares(5, 10.0, 100.0), which has no condition on the weight")


@check(
    "Decorating runs neither the function nor the check",
    category="edge",
    concept="py.decorators",
    feedback="Only the wrapper should call `check` and `func`. The two outer layers just build and "
    "return the next layer in.",
)
def decorating_runs_nothing(s):
    calls = []
    checked = []

    def recording_check(weight, price, portfolio_value):
        checked.append(weight)
        return True

    guarded = guard(s, "precondition", recording_check, WEIGHT_MESSAGE, fresh_target_shares(calls))
    expect.equal(len(checked), 0, what="the number of times the check ran while the function was being decorated")
    expect.equal(len(calls), 0, what="the number of times the function ran while it was being decorated")
    call("target_shares(0.5, 10.0, 100.0)", guarded, 0.5, 10.0, 100.0)
    expect.equal(checked, [0.5], what="the weights the check was shown after one call")
    expect.equal(len(calls), 1, what="the number of times the function ran after one call")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.higher_order",
    feedback="A hidden case guards functions whose correct result is zero, None or an empty list, a "
    "function that takes no arguments, and conditions that answer with something other than True or "
    "False. A result that is falsy is still the result: return it unchanged whenever the check passes. "
    "Treat any false value from a check (False, 0, None, an empty string) as a failure and any true "
    "value as a pass.",
)
def falsy_results_and_truthy_checks(s):
    def no_trade(weight, price, portfolio_value):
        return 0

    def nothing_to_report():
        return None

    def breaches(limits):
        return [limit for limit in limits if limit < 0]

    zero = guard(s, "postcondition", not_negative, ORDER_MESSAGE, no_trade)
    zero = guard(s, "precondition", weight_ok, WEIGHT_MESSAGE, zero)
    result = call("the function", zero, 0.0, 10.0, 100.0)
    expect.true(result == 0 and not isinstance(result, bool), f"A result of 0 came back as {short(result)}.")

    quiet = guard(s, "postcondition", lambda result: result is None, "should return nothing", nothing_to_report)
    quiet = guard(s, "precondition", lambda: True, "never refused", quiet)
    expect.true(call("the function", quiet) is None, "A result of None should come back as None.")

    empty = guard(s, "postcondition", lambda found: len(found) == 0, "limits breached", breaches)
    result = call("the function", empty, [0.1, 0.2])
    expect.true(result == [] and isinstance(result, list), f"An empty list came back as {short(result)}.")
    refusal("the function", empty, [0.1, -0.2])

    truthy = guard(s, "precondition", lambda ticker: ticker, "a ticker is required", lambda ticker: ticker.upper())
    expect.equal(call("the function", truthy, "fnm"), "FNM", what="the result")
    refusal("the function", truthy, "")
    counted = guard(s, "postcondition", lambda found: len(found), "nothing found", lambda items: list(items))
    expect.equal(call("the function", counted, ("FNM", "SLP")), ["FNM", "SLP"], what="the result")
    refusal("the function", counted, ())
