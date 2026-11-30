from qcheck import check, expect

COMPOUND = (
    "The drag is the gap between two compounded values, not the fee multiplied by the number of years. "
    "Grow the portfolio twice, once at each rate, and subtract."
)


@check("One year: 1% of 1,000 is 10", concept="fin.compounding")
def one_year(s):
    s.expect_call("fee_drag", 1000.0, 0.10, 0.01, 1, returns=10.0, tol=1e-9)


@check("Two years: the drag is 21.90, not 20", concept="fin.compounding", feedback=COMPOUND)
def two_years(s):
    s.expect_call("fee_drag", 1000.0, 0.10, 0.01, 2, returns=21.9, tol=1e-9)


@check("Twenty years on a million at 7%", category="numerical", concept="fin.compounding", feedback=COMPOUND)
def twenty_years(s):
    expected = 1_000_000.0 * (1.07**20 - 1.06**20)
    actual = s.call("fee_drag", 1_000_000.0, 0.07, 0.01, 20)
    expect.close(actual, expected, rel=1e-9, what="fee_drag(1000000.0, 0.07, 0.01, 20)")


@check("No fee, no drag", category="edge", concept="fin.compounding")
def zero_fee(s):
    s.expect_call("fee_drag", 250_000.0, 0.06, 0.0, 15, returns=0.0, tol=1e-6)


@check("Zero years, no drag", category="edge", concept="fin.compounding")
def zero_years(s):
    s.expect_call("fee_drag", 250_000.0, 0.06, 0.0125, 0, returns=0.0, tol=1e-9)
