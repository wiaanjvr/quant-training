def filter_holdings(holdings, predicate):
    ...


def concentration(holdings, n=3):
    ...


def weight_by_sector(holdings):
    ...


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
