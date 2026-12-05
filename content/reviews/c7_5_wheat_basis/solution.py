def hedged_price(futures_at_start, futures_at_close, spot_at_close):
    """Price received: grain sold at spot, short futures closed."""
    return spot_at_close + (futures_at_start - futures_at_close)


def closing_basis(spot_at_close, futures_at_close):
    """Spot minus futures when the hedge is lifted."""
    return spot_at_close - futures_at_close


print(hedged_price(5840, 5520, 5410), closing_basis(5410, 5520))
