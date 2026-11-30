def apply_trade(holdings, ticker, quantity):
    """A new holdings dict with `quantity` shares of `ticker` bought (or sold, if negative)."""
    updated = dict(holdings)
    updated[ticker] = updated.get(ticker, 0) + quantity
    return updated
