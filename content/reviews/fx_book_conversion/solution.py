def to_base(values, rate):
    """New dict of the same tickers with each market value multiplied by the exchange rate."""
    return {ticker: value * rate for ticker, value in values.items()}


def large_positions(values, threshold):
    """Sorted list of the tickers whose market value is at least `threshold`."""
    return sorted(ticker for ticker, value in values.items() if value >= threshold)
