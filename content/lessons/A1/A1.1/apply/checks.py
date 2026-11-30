from qcheck import check, expect


@check("future_value: 1,000 at 10% for 2 years is 1,210", concept="fin.compounding")
def fv_basic(s):
    s.expect_call("future_value", 1000.0, 0.10, 2, returns=1210.0, tol=1e-6)


@check("future_value: zero years leaves the value unchanged", category="edge", concept="fin.compounding")
def fv_zero_years(s):
    s.expect_call("future_value", 2500.0, 0.07, 0, returns=2500.0, tol=1e-9)


@check("cagr: doubling in one year is 1.0", concept="fin.compounding")
def cagr_one_year(s):
    s.expect_call("cagr", 100.0, 200.0, 1, returns=1.0, tol=1e-9)


@check(
    "cagr: 1,000 to 1,210 over 2 years is 0.10",
    concept="fin.compounding",
    feedback="CAGR is not the total return divided by the number of years. That ignores compounding. "
    "It is the rate which, compounded for `years`, reproduces the ending value.",
)
def cagr_two_years(s):
    s.expect_call("cagr", 1000.0, 1210.0, 2, returns=0.10, tol=1e-9)


@check("cagr: a falling value gives a negative rate", category="edge", concept="fin.compounding")
def cagr_decline(s):
    s.expect_call("cagr", 1000.0, 810.0, 2, returns=-0.10, tol=1e-9)


@check(
    "Growing a value at its own CAGR reproduces the ending value",
    category="numerical",
    concept="fin.compounding",
    feedback="`cagr` and `future_value` must be exact inverses of each other. If this fails while the "
    "simpler checks pass, look at how `years` enters each formula.",
)
def round_trip(s):
    for start, end, years in [(4_200_000.0, 6_930_000.0, 7), (125_000.0, 98_000.0, 3), (50.0, 51.0, 12)]:
        rate = s.call("cagr", start, end, years)
        grown = s.call("future_value", start, rate, years)
        expect.close(grown, end, rel=1e-9, what=f"future_value({start}, cagr({start}, {end}, {years}), {years})")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.numeric_types",
    feedback="A hidden case uses a holding period that is not a whole number of years. The power operator "
    "`**` handles fractional exponents; integer-only arithmetic (`//`) does not.",
)
def fractional_years(s):
    s.expect_call("cagr", 800_000.0, 1_000_000.0, 2.5, returns=(1_000_000 / 800_000) ** (1 / 2.5) - 1, tol=1e-9)
    s.expect_call("future_value", 100.0, 0.06, 0.5, returns=100 * 1.06**0.5, tol=1e-9)
