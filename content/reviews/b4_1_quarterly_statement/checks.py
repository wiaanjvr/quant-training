import math

from qcheck import check, expect, short

STATEMENT = [0.021, 0.018, -0.034, 0.026, 0.012, 0.019, -0.008, 0.024, 0.015, 0.011]


def reference(returns):
    growth = 1.0
    for r in returns:
        growth *= 1 + r
    n = len(returns)
    mean = sum(returns) / n
    sd = math.sqrt(sum((r - mean) ** 2 for r in returns) / (n - 1))
    return growth ** (4 / n) - 1, sd * 2


def result(s, returns, label):
    got = s.call("annualise_quarterly", returns)
    expect.true(isinstance(got, tuple) and len(got) == 2,
                f"`annualise_quarterly({label})` should return a tuple of two numbers, but it returned {short(got)}.")
    return got


@check("The statement: compound annual return and annualised volatility", concept="stat.annualisation",
       feedback="Compound the quarters (multiply 1 + r) and raise the total growth to the power 4 / n. The volatility is "
       "the sample standard deviation of the quarters times the square root of 4, not times 4.")
def statement(s):
    got, ref = result(s, STATEMENT, "statement"), reference(STATEMENT)
    expect.close(got[0], ref[0], kind="closed_form", what="annualise_quarterly(statement)[0]")
    expect.close(got[1], ref[1], kind="closed_form", what="annualise_quarterly(statement)[1]")


@check("The volatility is a sample standard deviation", category="numerical", concept="stat.annualisation",
       feedback="Divide by n - 1: `np.std(r, ddof=1)`. With five quarters, dividing by n understates the spread by more "
       "than 10%.")
def ddof(s):
    quarters = [0.05, -0.02, 0.03, 0.00, 0.01]
    expect.close(result(s, quarters, quarters)[1], reference(quarters)[1], kind="closed_form",
                 what=f"annualise_quarterly({quarters})[1]")


@check("Exactly one year: the annual return is the total return", category="edge", concept="stat.annualisation",
       feedback="Four quarters compound to one year, so the exponent 4 / n is 1.")
def one_year(s):
    quarters = [0.02, -0.01, 0.03, 0.015]
    total = (1.02 * 0.99 * 1.03 * 1.015) - 1
    expect.close(result(s, quarters, quarters)[0], total, kind="closed_form", what=f"annualise_quarterly({quarters})[0]")


@check("A record shorter than a year raises ValueError", category="edge", concept="stat.annualisation",
       feedback="Three quarters raised to the power 4 / 3 would be an extrapolation. Check the length first and raise "
       "`ValueError`.")
def too_short(s):
    expect.raises(ValueError, s.fn("annualise_quarterly"), [0.02, 0.03, 0.01])
