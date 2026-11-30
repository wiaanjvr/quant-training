from qcheck import check, expect


@check(
    "Float noise is not a break",
    concept="py.float_precision",
    feedback="The same price reached by two calculations can differ in its last binary digits. Compare "
    "within a tolerance, never with `==`.",
)
def float_noise(s):
    s.expect_call("prices_match", 0.1 + 0.2, 0.3, 4, returns=True)


@check("A difference in the fourth decimal place is a break", concept="py.float_precision")
def real_break(s):
    s.expect_call("prices_match", 1.2345, 1.2347, 4, returns=False)


@check("A difference beyond the quoted precision still matches", concept="py.float_precision")
def below_precision(s):
    s.expect_call("prices_match", 1.23451, 1.23454, 4, returns=True)


@check(
    "The tolerance follows the number of decimal places",
    category="edge",
    concept="py.float_precision",
    feedback="The same pair of prices can match at two decimal places and break at three. The tolerance "
    "is half of the last quoted digit, so it must be computed from `decimals`.",
)
def tolerance_scales(s):
    s.expect_call("prices_match", 101.123, 101.1238, 2, returns=True)
    s.expect_call("prices_match", 101.123, 101.1238, 3, returns=False)


@check(
    "The order of the prices does not matter, and the answer is a bool",
    category="edge",
    concept="py.float_precision",
    feedback="The difference between two prices can be negative. Its size is what matters.",
)
def symmetric(s):
    s.expect_call("prices_match", 1.2347, 1.2345, 4, returns=False)
    expect.is_type(s.call("prices_match", 9.5, 9.5, 3), bool, what="prices_match(9.5, 9.5, 3)")
