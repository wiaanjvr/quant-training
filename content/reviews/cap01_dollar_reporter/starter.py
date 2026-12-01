def market_value(amount, currency, base, usd_per_unit):
    """`amount` in `currency`, converted into `base` with rates in US dollars per unit."""
    ...


def price_to_earnings(close, shares_m, listing, net_income_m, reporting, usd_per_unit):
    """Market capitalisation over net income, each converted from its own currency; NaN without earnings."""
    ...


rates = {"GBP": 1.25, "EUR": 1.08, "ZAR": 0.055}
print(market_value(100.0, "GBP", "ZAR", rates))
print(price_to_earnings(8.40, 120.0, "GBP", 95.0, "USD", rates))
