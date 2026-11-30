from qcheck import check, expect


@check("chain_returns: +10% then +10% is 0.21", concept="fin.compounding")
def chain_gains(s):
    s.expect_call("chain_returns", 0.10, 0.10, returns=0.21, tol=1e-12)


@check(
    "chain_returns: returns compound, they do not add",
    concept="fin.compounding",
    feedback="Adding the two returns is only an approximation, and a poor one for large moves. "
    "Combine growth factors instead.",
)
def chain_asymmetry(s):
    s.expect_call("chain_returns", 0.50, -0.50, returns=-0.25, tol=1e-12)


@check("annualise: a one-year holding period is unchanged", category="edge", concept="fin.compounding")
def annualise_identity(s):
    s.expect_call("annualise", 0.08, 365, returns=0.08, tol=1e-12)


@check("annualise: 21% over two years is 10% a year", concept="fin.compounding")
def annualise_two_years(s):
    s.expect_call("annualise", 0.21, 730, returns=0.10, tol=1e-9)


@check("amounts_agree: 0.1 + 0.2 agrees with 0.3", concept="py.float_precision")
def agree_float_noise(s):
    s.expect_call("amounts_agree", 0.1 + 0.2, 0.3, returns=True)


@check("amounts_agree: a one-cent break is detected", concept="py.float_precision")
def agree_one_cent(s):
    s.expect_call("amounts_agree", 100.00, 100.01, returns=False)


@check(
    "amounts_agree returns a bool",
    category="quality",
    concept="py.functions_intro",
    feedback="A yes-or-no question should return True or False, so that callers can write "
    "`if amounts_agree(a, b):`. A comparison such as `x < y` already evaluates to a bool.",
)
def agree_type(s):
    expect.is_type(s.call("amounts_agree", 5.0, 5.0), bool, what="amounts_agree(5.0, 5.0)")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="fin.compounding",
    feedback="A hidden case chains returns that include a loss and a zero. Check that your function works "
    "with growth factors below 1 and exactly 1.",
)
def chain_hidden(s):
    s.expect_call("chain_returns", -0.20, 0.25, returns=0.0, tol=1e-12)
    s.expect_call("chain_returns", 0.0, -0.075, returns=-0.075, tol=1e-12)
    s.expect_call("chain_returns", -0.10, -0.10, returns=-0.19, tol=1e-12)


@check(
    "Hidden check",
    hidden=True,
    category="numerical",
    concept="fin.compounding",
    feedback="A hidden case annualises a short holding period and a loss. The number of holding periods in "
    "a year is 365 / days, and it is an exponent, not a multiplier: multiplying the return by it ignores "
    "compounding.",
)
def annualise_hidden(s):
    s.expect_call("annualise", 0.02, 30, returns=1.02 ** (365 / 30) - 1, tol=1e-9)
    s.expect_call("annualise", -0.05, 90, returns=0.95 ** (365 / 90) - 1, tol=1e-9)
    s.expect_call("annualise", 0.001, 1, returns=1.001**365 - 1, tol=1e-9)


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.float_precision",
    feedback="A hidden case compares amounts in both orders, negative amounts, and nine-figure balances. "
    "The difference can be negative; its size is what matters.",
)
def agree_hidden(s):
    s.expect_call("amounts_agree", 100.01, 100.00, returns=False)
    s.expect_call("amounts_agree", -2500.004, -2500.0, returns=True)
    s.expect_call("amounts_agree", 40_000_000.0 + 0.1 + 0.2, 40_000_000.3, returns=True)
    s.expect_call("amounts_agree", 987_654_321.10, 987_654_321.12, returns=False)
