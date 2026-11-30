def price_after(start_price, period_return):
    """Price after earning period_return (a decimal) from start_price."""
    return start_price * (1 + period_return)


def price_before(end_price, period_return):
    """Starting price that grows to end_price after earning period_return (a decimal)."""
    return end_price / (1 + period_return)
