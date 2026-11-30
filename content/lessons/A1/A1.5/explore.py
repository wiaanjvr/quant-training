# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.

holdings = [
    {"ticker": "HLX", "weight": 0.12, "return_1y": 0.18, "pe": 14.2},
    {"ticker": "ORB", "weight": 0.31, "return_1y": -0.04, "pe": 9.8},
    {"ticker": "VHG", "weight": 0.07, "return_1y": 0.26, "pe": 31.5},
    {"ticker": "KDR", "weight": 0.27, "return_1y": 0.09, "pe": None},    # no meaningful P/E
    {"ticker": "TMS", "weight": 0.23, "return_1y": 0.02, "pe": 18.0},
]


def by_weight(holding):
    """Sort key: a holding's portfolio weight, as a decimal."""
    return holding["weight"]


ranked = sorted(holdings, key=by_weight, reverse=True)
print("By weight:", [holding["ticker"] for holding in ranked])
print("Largest:  ", max(holdings, key=by_weight)["ticker"])


# A function with a bug that a single call will never show.
def add_ticker(ticker, watchlist=[]):
    """Add a ticker to a watchlist and return the watchlist."""
    watchlist.append(ticker)
    return watchlist


print(add_ticker("HLX"))
