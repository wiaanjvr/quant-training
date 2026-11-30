def rank_holdings(holdings, key_name, descending=True):
    """Return a new list of the holdings ordered by holding[key_name], largest first by default."""
    # Replace the line below. sorted() takes key= and reverse= arguments.
    return holdings


def top_n(holdings, key_name, n=5):
    """Return the n holdings with the largest holding[key_name] (all of them if there are fewer)."""
    return holdings


def tickers(holdings):
    """Return the list of tickers, in the order given."""
    return []


# Try your functions here. Run executes this file; Submit assesses the functions.
pack = [
    {"ticker": "HLX", "weight": 0.12, "return_1y": 0.18, "pe": 14.2},
    {"ticker": "ORB", "weight": 0.31, "return_1y": -0.04, "pe": 9.8},
    {"ticker": "VHG", "weight": 0.07, "return_1y": 0.26, "pe": 31.5},
]
print(tickers(rank_holdings(pack, "weight")))
