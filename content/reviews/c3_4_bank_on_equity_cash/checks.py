from qcheck import check, expect

GARROWBY = [3050.0, 3180.0, 3300.0, 3410.0, 3500.0]


def reference(flows, r, g):
    value = sum(f / (1 + r) ** k for k, f in enumerate(flows, start=1))
    return value + flows[-1] * (1 + g) / (r - g) / (1 + r) ** len(flows)


@check(
    "Garrowby Bank at 10.0%, then 3% growth",
    concept="val.fcfe",
    feedback="Discount the five years at the cost of equity, the first one year away, and add the terminal value "
    "discounted from the end of year five.",
)
def garrowby(s):
    s.expect_call("equity_value", list(GARROWBY), 0.10, 0.03, returns=reference(GARROWBY, 0.10, 0.03), rel=1e-9)


@check(
    "A single forecast year",
    category="edge",
    concept="val.fcff_dcf",
    feedback="With one forecast year the terminal value stands at the end of year one and is discounted once.",
)
def one_year(s):
    s.expect_call("equity_value", [100.0], 0.10, 0.02, returns=reference([100.0], 0.10, 0.02), rel=1e-9)


@check("A cost of equity at or below growth is refused", category="edge", concept="val.fcfe")
def refuses(s):
    expect.raises(ValueError, s.fn("equity_value"), list(GARROWBY), 0.03, 0.03, what="equity_value(fcfe, 0.03, 0.03)")
