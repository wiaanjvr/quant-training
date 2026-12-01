# Kestrel Capital (KSC), USD: the visible book at 15:00 on 30 October 2026, best levels first.
bids = [(164.80, 120), (164.65, 150), (164.50, 200), (164.30, 180), (164.10, 250),
        (163.90, 300), (163.60, 220), (163.30, 350), (162.90, 280), (162.40, 400)]
asks = [(165.00, 100), (165.15, 160), (165.30, 200), (165.50, 150), (165.70, 260),
        (165.95, 300), (166.20, 240), (166.60, 380), (167.00, 300), (167.50, 420)]


def mid_and_spread(bids, asks):
    """(mid, spread in basis points of the mid) from the best bid and the best ask."""
    pass


def spread_in_ticks(bid, ask, tick):
    """The spread as a whole number of ticks, an int."""
    pass


def walk_book(levels, quantity):
    """(filled, volume-weighted average price) of a market order walking levels, best first."""
    pass


print(mid_and_spread(bids, asks))
print(spread_in_ticks(164.80, 165.00, 0.01))
print(walk_book(bids, 1_000))
