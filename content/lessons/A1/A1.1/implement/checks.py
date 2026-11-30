from qcheck import check, expect

PERCENT = (
    "The firm's convention is a decimal: 10% is 0.10. If your answer is 100 times too large, "
    "you are returning a percentage."
)


@check("A rise from 100 to 110 is a return of 0.10", concept="fin.simple_return", feedback=PERCENT)
def gain(s):
    s.expect_call("simple_return", 100.0, 110.0, returns=0.10)


@check("A fall from 80 to 60 is a return of -0.25", concept="fin.simple_return", feedback=PERCENT)
def loss(s):
    s.expect_call("simple_return", 80.0, 60.0, returns=-0.25)


@check("An unchanged price is a return of 0.0", category="edge", concept="fin.simple_return")
def unchanged(s):
    s.expect_call("simple_return", 42.5, 42.5, returns=0.0)


@check("The return is measured against the starting price", concept="fin.simple_return")
def reference_point(s):
    s.expect_call("simple_return", 50.0, 100.0, returns=1.0)


@check("total_return counts income", concept="fin.simple_return")
def with_income(s):
    s.expect_call("total_return", 100.0, 104.0, 3.0, returns=0.07)


@check("With no income, total_return equals simple_return", category="edge", concept="fin.simple_return")
def zero_income(s):
    plain = s.call("simple_return", 250.0, 240.0)
    total = s.call("total_return", 250.0, 240.0, 0.0)
    expect.close(total, plain, what="total_return(250.0, 240.0, 0.0)")


@check(
    "Results are not rounded",
    category="numerical",
    concept="py.float_precision",
    feedback="Return the full-precision result. Rounding inside a calculation discards information that "
    "later calculations need; round only when a number is shown to a person.",
)
def unrounded(s):
    s.expect_call("simple_return", 3.0, 4.0, returns=1 / 3, tol=1e-12)


@check(
    "Functions return their result",
    concept="py.functions_intro",
    feedback="`print` shows a value on screen; `return` hands it back to the caller. Other code can only "
    "use a value that was returned.",
)
def returns_value(s):
    value = s.call("simple_return", 10.0, 11.0)
    expect.true(value is not None, "`simple_return(10.0, 11.0)` gave None. Did you `print` instead of `return`?")
    expect.is_type(value, (int, float), what="simple_return(10.0, 11.0)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.simple_return",
    feedback="A hidden case uses prices that are not round numbers, including prices below 1. "
    "The same formula should hold for any positive starting price.",
)
def odd_prices(s):
    s.expect_call("simple_return", 0.84, 0.63, returns=-0.25)
    s.expect_call("total_return", 37.5, 39.0, 2.25, returns=0.1)
