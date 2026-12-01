def trust_returns(price_start, nav_start, price_end, nav_end):
    """(price_return, nav_return, discount_effect)."""
    price_return = price_end / price_start - 1
    nav_return = nav_end / nav_start - 1
    return price_return, nav_return, (1 + price_return) / (1 + nav_return) - 1


print(trust_returns(1.1455, 1.2649, 1.2710, 1.3793))
