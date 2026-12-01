from qcheck import check, expect


def finite(first, g, r, n):
    total, payment = 0.0, first
    for t in range(1, n + 1):
        total += payment / (1 + r) ** t
        payment *= 1 + g
    return total


@check(
    "For ever: GBP 250,000 rising 3% a year at 6.5%",
    concept="val.gordon_growth",
    feedback="The first payment is given directly, so it goes on top of the formula as it is. Growing it once more "
    "would value the stream from year 2 onwards.",
)
def perpetual(s):
    s.expect_call("capital_needed", 250_000.0, 0.03, 0.065, returns=250_000.0 / 0.035, rel=1e-9)


@check(
    "Twenty years of payments",
    concept="val.present_value",
    feedback="A fixed term is a sum of discounted payments: the first at year 1 is the first payment itself, and "
    "each later one is `growth` larger than the one before.",
)
def twenty_years(s):
    s.expect_call("capital_needed", 250_000.0, 0.03, 0.065, years=20, returns=finite(250_000.0, 0.03, 0.065, 20), rel=1e-9)


@check("A fixed term with growth equal to the rate", category="edge", concept="val.present_value")
def growth_equals_rate(s):
    s.expect_call("capital_needed", 100.0, 0.05, 0.05, years=10, returns=finite(100.0, 0.05, 0.05, 10), rel=1e-9)


@check(
    "Growth at or above the rate for ever is refused",
    category="edge",
    concept="val.gordon_growth",
    feedback="For ever, a payment growing at least as fast as the rate has no finite present value. Raise "
    "ValueError instead of dividing.",
)
def refuses(s):
    expect.raises(ValueError, s.fn("capital_needed"), 100.0, 0.07, 0.065, what="capital_needed(100.0, 0.07, 0.065)")
