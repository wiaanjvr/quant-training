def protected_value(shares, strike, premium, prices):
    """Value at expiry of the shares plus puts on them, less the puts' cost, at each price."""
    put = lambda price: max(strike - price, 0.0)
    return [shares * (price + put(price) - premium) for price in prices]


print(protected_value(20_000, 8.00, 0.35, [6.50, 8.00, 8.35, 9.50]))
