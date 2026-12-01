import pytest


# The firm's function. Leave it as it is and write its tests underneath.
def max_drawdown(prices):
    """Worst fall from a running peak, as a negative decimal: -0.20 is a fall of 20%.

    Returns 0.0 if the prices never fall below an earlier high.
    Raises ValueError if there are no prices.
    """
    if not prices:
        raise ValueError("prices is empty")
    peak = prices[0]
    worst = 0.0
    for price in prices:
        if price > peak:
            peak = price
        drawdown = price / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


# Your tests: plain functions whose names start with test_ and which take no arguments.
