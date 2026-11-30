def rank_holdings(holdings, key_name, descending=True):
    """Return a new list of the holdings ordered by holding[key_name], largest first by default."""
    return sorted(holdings, key=lambda holding: holding[key_name], reverse=descending)


def top_n(holdings, key_name, n=5):
    """Return the n holdings with the largest holding[key_name] (all of them if there are fewer)."""
    return rank_holdings(holdings, key_name)[:n]


def tickers(holdings):
    """Return the list of tickers, in the order given."""
    return [holding["ticker"] for holding in holdings]
