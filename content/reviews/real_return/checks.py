from qcheck import check, expect

DIVIDE = (
    "Subtracting inflation from the return is only an approximation. Purchasing power grows by the "
    "money's growth factor divided by the growth factor of prices."
)


@check("9% nominal with 6% inflation is about 2.83% real", concept="fin.compounding", feedback=DIVIDE)
def the_draft_note(s):
    s.expect_call("real_return", 0.09, 0.06, returns=1.09 / 1.06 - 1, tol=1e-9)


@check("With no inflation, real equals nominal", category="edge", concept="fin.compounding")
def no_inflation(s):
    s.expect_call("real_return", 0.05, 0.0, returns=0.05, tol=1e-12)


@check("A return that only matches inflation is a real return of zero", category="edge", concept="fin.compounding")
def matches_inflation(s):
    s.expect_call("real_return", 0.06, 0.06, returns=0.0, tol=1e-12)


@check("Inflation above the return gives a real loss", concept="fin.compounding", feedback=DIVIDE)
def real_loss(s):
    s.expect_call("real_return", 0.04, 0.10, returns=1.04 / 1.10 - 1, tol=1e-9)


@check("High inflation: 50% nominal with 40% inflation", category="numerical", concept="fin.compounding", feedback=DIVIDE)
def high_inflation(s):
    s.expect_call("real_return", 0.50, 0.40, returns=1.5 / 1.4 - 1, tol=1e-9)


@check("Falling prices raise the real return", category="edge", concept="fin.compounding", feedback=DIVIDE)
def deflation(s):
    s.expect_call("real_return", 0.02, -0.01, returns=1.02 / 0.99 - 1, tol=1e-9)
