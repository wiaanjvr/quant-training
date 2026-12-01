# Kestrel Physical Gold ETC (KGLD), USD: this morning's quote.
bid, ask = 37.46, 37.50


def round_trip_cost(bid, ask, units, commission_rate):
    """USD lost by buying units at the ask and selling them straight back at the bid, with commission."""
    pass


def round_trip_bps(bid, ask, units, commission_rate):
    """The round-trip cost in basis points of the units' value at the mid."""
    pass


print(round_trip_cost(bid, ask, 2_000, 0.0010), round_trip_bps(bid, ask, 2_000, 0.0010))
