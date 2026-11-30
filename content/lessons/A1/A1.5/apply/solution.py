def filter_holdings(holdings, predicate):
    """Return a new list of the holdings for which predicate(holding) is true, in the order given."""
    return [holding for holding in holdings if predicate(holding)]


def concentration(holdings, n=3):
    """Return the combined weight (a decimal) of the n largest positions by weight."""
    ranked = sorted(holdings, key=lambda holding: holding["weight"], reverse=True)
    return sum(holding["weight"] for holding in ranked[:n])


def weight_by_sector(holdings):
    """Return a dict of sector -> total weight (a decimal) held in that sector."""
    totals = {}
    for holding in holdings:
        sector = holding["sector"]
        totals[sector] = totals.get(sector, 0.0) + holding["weight"]
    return totals


# Scratch area: check the Marchetti portfolio against both mandate limits
# (three largest positions at most 0.50; any one sector at most 0.35).
marchetti = [
    {"ticker": "HLX", "sector": "Healthcare", "weight": 0.14, "return_1y": 0.18, "pe": 14.2},
    {"ticker": "ORB", "sector": "Consumer", "weight": 0.22, "return_1y": -0.04, "pe": 9.8},
    {"ticker": "VHG", "sector": "Technology", "weight": 0.09, "return_1y": 0.26, "pe": 31.5},
    {"ticker": "KDR", "sector": "Industrials", "weight": 0.17, "return_1y": 0.09, "pe": None},
    {"ticker": "TMS", "sector": "Technology", "weight": 0.19, "return_1y": 0.02, "pe": 18.0},
    {"ticker": "PYR", "sector": "Technology", "weight": 0.11, "return_1y": -0.11, "pe": 44.0},
    {"ticker": "SLT", "sector": "Utilities", "weight": 0.08, "return_1y": 0.05, "pe": 12.5},
]

print("Three largest positions:", round(concentration(marchetti), 4), "(limit 0.50)")
for sector, weight in weight_by_sector(marchetti).items():
    print(sector, round(weight, 4), "(limit 0.35)")

lost_money = filter_holdings(marchetti, lambda holding: holding["return_1y"] < 0)
no_pe = filter_holdings(marchetti, lambda holding: holding["pe"] is None)
print("Lost money over the year:", [holding["ticker"] for holding in lost_money])
print("No meaningful P/E:", [holding["ticker"] for holding in no_pe])
