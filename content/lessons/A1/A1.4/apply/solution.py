def max_drawdown(prices):
    """Maximum drawdown of a price series, as a negative decimal (0.0 if it never falls)."""
    if len(prices) < 2:
        return 0.0
    peak = prices[0]
    worst = 0.0
    for price in prices:
        if price > peak:
            peak = price
        drawdown = price / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


def position_weights(holdings):
    """New dict of ticker -> weight (decimals summing to one) from a dict of ticker -> market value."""
    total = 0.0
    for value in holdings.values():
        total += value
    weights = {}
    for ticker, value in holdings.items():
        weights[ticker] = value / total
    return weights


def largest_position(holdings):
    """Ticker with the highest market value (the first one on a tie), or None for an empty dict."""
    best_ticker = None
    best_value = None
    for ticker, value in holdings.items():
        if best_value is None or value > best_value:
            best_ticker = ticker
            best_value = value
    return best_ticker


# Scratch area: one Hartwell holding's month-end prices, and the Hartwell portfolio by market value.
hlx_prices = [100, 104, 112, 108, 96, 91, 99, 107, 118, 111, 103, 109]
hartwell = {"HLX": 1_840_000.0, "ORB": 3_105_000.0, "VHG": 920_000.0, "KDR": 2_300_000.0}

print("HLX maximum drawdown:", round(max_drawdown(hlx_prices), 4))
for ticker, weight in position_weights(hartwell).items():
    print(ticker, round(weight, 4))
print("Largest position:", largest_position(hartwell))
