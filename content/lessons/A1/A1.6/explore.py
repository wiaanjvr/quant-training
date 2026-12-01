# Explore: change the code, run, look at the output and the Variables panel.
# Nothing here is graded.

# Eight rows of Monday's vendor feed, as they arrive: every value is text.
feed = [
    {"ticker": "ALD", "price": "66.43", "eps": "3.70"},
    {"ticker": "BWS", "price": "10.59", "eps": "0.32"},
    {"ticker": "OKG", "price": "0.00", "eps": "3.37"},       # suspended listing: the vendor sends a zero
    {"ticker": "DNP", "price": "134.35", "eps": "7.27"},
    {"ticker": "HLD", "price": "n/a", "eps": "-1.92"},
    {"ticker": "QLN", "price": "114.59", "eps": "3.81"},
    {"ticker": "VRC", "eps": "2.09"},                         # the price field is missing altogether
    {"ticker": "KSC", "price": "-164.90", "eps": "23.45"},    # a sign has gone wrong somewhere upstream
]

# The analyst's "fix": the whole loop inside one try, and an except that swallows everything.
earnings_yields = {}
try:
    for row in feed:
        price = float(row["price"])
        eps = float(row["eps"])
        earnings_yields[row["ticker"]] = eps / price    # earnings yield: EPS as a fraction of the price
except:
    pass

print(len(earnings_yields), "of", len(feed), "companies screened")
for ticker, earnings_yield in earnings_yields.items():
    print(f"{ticker:<5}{earnings_yield:>8.2%}")
