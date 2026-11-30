def position_weight(values, ticker):
    """Weight of one position in the portfolio, as a decimal (0.0 if not held)."""
    return values.get(ticker, 0.0) / sum(values.values())


def weight_after_purchase(values, ticker, amount):
    """Weight of the position after `amount` of new money is invested in it."""
    new_position = values.get(ticker, 0.0) + amount
    new_total = sum(values.values()) + amount
    return new_position / new_total
