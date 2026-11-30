def max_drawdown(prices):
    """Maximum drawdown of a price series, as a negative decimal (0.0 if it never falls)."""
    ...


def position_weights(holdings):
    """New dict of ticker -> weight (decimals summing to one) from a dict of ticker -> market value."""
    ...


def largest_position(holdings):
    """Ticker with the highest market value (the first one on a tie), or None for an empty dict."""
    ...


# Scratch area: one Hartwell holding's month-end prices, and the Hartwell portfolio by market value.
hlx_prices = [100, 104, 112, 108, 96, 91, 99, 107, 118, 111, 103, 109]
hartwell = {"HLX": 1_840_000.0, "ORB": 3_105_000.0, "VHG": 920_000.0, "KDR": 2_300_000.0}
