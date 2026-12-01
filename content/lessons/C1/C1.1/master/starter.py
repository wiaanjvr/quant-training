# Six closes (GBP, as printed) for four GBP-listed companies. Pellow (PLW) split 2 for 1 from 15 June.
closes = {
    "PLW": {"2026-06-10": 30.63, "2026-06-11": 30.39, "2026-06-12": 30.21, "2026-06-15": 15.16, "2026-06-16": 14.73, "2026-06-17": 14.69},
    "BWS": {"2026-06-10": 10.40, "2026-06-11": 10.47, "2026-06-12": 10.52, "2026-06-15": 10.31, "2026-06-16": 10.44, "2026-06-17": 10.58},
    "TRS": {"2026-06-10": 9.12, "2026-06-11": 9.05, "2026-06-12": 8.97, "2026-06-15": 8.90, "2026-06-16": 8.81, "2026-06-17": 8.86},
    "STC": {"2026-06-10": 10.95, "2026-06-11": 10.99, "2026-06-12": 10.90, "2026-06-15": 10.86, "2026-06-16": 10.93, "2026-06-17": 10.97},
}
# Shares in issue (millions) on the first date.
shares = {"PLW": 18.4, "BWS": 189.7923, "TRS": 165.1755, "STC": 312.4492}
# Splits inside the window: ticker -> (ex_date, new shares per old share).
splits = {"PLW": ("2026-06-15", 2)}


def cap_weights(prices, shares):
    """Weights by market capitalisation, from one date's prices and shares in issue."""
    pass


def price_weighted_index(closes, splits, base=100.0):
    """Price-weighted index level on each date, continuous across splits."""
    pass


def cap_weighted_index(closes, shares, splits, base=100.0):
    """Capitalisation-weighted index level on each date."""
    pass


print(price_weighted_index(closes, splits))
print(cap_weighted_index(closes, shares, splits))
