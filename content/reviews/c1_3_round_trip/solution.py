# Kestrel Physical Gold ETC (KGLD), USD: this morning's quote.
bid, ask = 37.46, 37.50


def round_trip_cost(bid, ask, units, commission_rate):
    """USD lost by buying units at the ask and selling them straight back at the bid, with commission."""
    bought = units * ask
    sold = units * bid
    return bought - sold + commission_rate * (bought + sold)


def round_trip_bps(bid, ask, units, commission_rate):
    """The round-trip cost in basis points of the units' value at the mid."""
    mid = (bid + ask) / 2
    return round_trip_cost(bid, ask, units, commission_rate) / (units * mid) * 10_000


print(round_trip_cost(bid, ask, 2_000, 0.0010), round_trip_bps(bid, ask, 2_000, 0.0010))
