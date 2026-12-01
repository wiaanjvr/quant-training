from qcheck import check, expect


def reference_bps(bid, ask, rate):
    """Per unit and relative to the mid: the spread over the mid, plus commission on both legs."""
    mid = (bid + ask) / 2
    return ((ask - bid) / mid + rate * 2) * 10_000


@check("The round trip pays the spread and two commissions", concept="fin.trading_costs",
       feedback="He buys at the ask and sells at the bid, so he loses the spread on every unit, and each leg pays commission on its own value.")
def cost(s):
    s.expect_call("round_trip_cost", 37.46, 37.50, 2_000, 0.0010, returns=2_000 * 0.04 + 0.0010 * 2_000 * (37.46 + 37.50), tol=0.005)


@check("With no commission, the cost is the spread", category="edge", concept="fin.bid_ask_spread",
       feedback="Without commission, a round trip at an unchanged quote costs exactly the spread times the units.")
def spread_only(s):
    s.expect_call("round_trip_cost", 18.08, 18.12, 500, 0.0, returns=500 * 0.04, tol=0.005)


@check("In basis points of the value at the mid", concept="fin.bid_ask_spread",
       feedback="Divide by the units valued at the mid, (bid + ask) / 2, not at the bid or the ask.")
def bps(s):
    s.expect_call("round_trip_bps", 37.46, 37.50, 2_000, 0.0010, returns=reference_bps(37.46, 37.50, 0.0010), rel=1e-9)
    s.expect_call("round_trip_bps", 164.80, 165.00, 300, 0.0005, returns=reference_bps(164.80, 165.00, 0.0005), rel=1e-9)
