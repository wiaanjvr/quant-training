def position_value(position):
    """Market value of one position, given as a tuple (ticker, shares, cost_price, price)."""
    ticker, shares, cost_price, price = position
    return shares * price


def position_return(position):
    """Simple return on one position since purchase, as a decimal."""
    ticker, shares, cost_price, price = position
    return (price - cost_price) / cost_price


def total_value(holdings):
    """Total market value of a holdings book (a dictionary of ticker to market value)."""
    return sum(holdings.values())


def weight_of(holdings, ticker):
    """Weight of one ticker in the book, as a decimal. 0.0 if the ticker is not held."""
    return holdings.get(ticker, 0) / total_value(holdings)


def unique_sectors(sectors):
    """Alphabetical list of the distinct sector names in a list that may contain repeats."""
    return sorted(set(sectors))
