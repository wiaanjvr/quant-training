# Kestrel Capital (KSC), USD: the visible book at 15:00 on 30 October 2026, best levels first.
bids = [(164.80, 120), (164.65, 150), (164.50, 200), (164.30, 180), (164.10, 250),
        (163.90, 300), (163.60, 220), (163.30, 350), (162.90, 280), (162.40, 400)]
asks = [(165.00, 100), (165.15, 160), (165.30, 200), (165.50, 150), (165.70, 260),
        (165.95, 300), (166.20, 240), (166.60, 380), (167.00, 300), (167.50, 420)]


def mid_and_spread(bids, asks):
    """(mid, spread in basis points of the mid) from the best bid and the best ask."""
    best_bid, best_ask = bids[0][0], asks[0][0]
    mid = (best_bid + best_ask) / 2
    return mid, (best_ask - best_bid) / mid * 10_000


def spread_in_ticks(bid, ask, tick):
    """The spread as a whole number of ticks, an int."""
    return round((ask - bid) / tick)


def walk_book(levels, quantity):
    """(filled, volume-weighted average price) of a market order walking levels, best first."""
    filled = 0
    value = 0.0
    for price, available in levels:
        if filled == quantity:
            break
        take = min(available, quantity - filled)
        filled += take
        value += take * price
    if filled == 0:
        return 0, None
    return filled, value / filled


print(mid_and_spread(bids, asks))
print(spread_in_ticks(164.80, 165.00, 0.01))
print(walk_book(bids, 1_000))
