import pytest


# Wednesday's rewrite of the dividend adjustment. It has two defects.
def total_return_index(prices, dividends, base=100.0):
    """Total return index of a holding: `base` on the first day, then growing by each day's total return.

    prices      closing prices, oldest first: at least one, every one greater than zero
    dividends   dividend per share paid on each day: the same length as prices, 0.0 where there was
                none, never negative
    base        the value of the index on the first day

    Each later day's value is the previous day's value multiplied by
    (prices[day] + dividends[day]) / prices[day - 1].
    The first day's dividend was earned before the index begins, and is not counted.

    Returns a new list of floats, one for each price. The lists passed in are left unchanged.
    Raises ValueError for empty prices, lists of different lengths, a price that is not greater than
    zero, or a negative dividend.
    """
    if not prices:
        raise ValueError("prices is empty")
    if len(prices) != len(dividends):
        raise ValueError("prices and dividends must be the same length")
    if min(prices) < 0:
        raise ValueError("every price must be greater than zero")
    if min(dividends) < 0:
        raise ValueError("a dividend cannot be negative")
    index = [float(base)]
    for day in range(1, len(prices)):
        growth = (prices[day] + dividends[day - 1]) / prices[day - 1]
        index.append(index[-1] * growth)
    return index


# Tobias's reproduction of the Lindqvist holding: 50 to 52, with a dividend of 1 on the final day.
# It fails. Keep it, and add your own tests underneath.
def test_dividend_on_the_final_day_is_counted():
    prices = [50.0, 52.0]
    dividends = [0.0, 1.0]
    assert total_return_index(prices, dividends) == pytest.approx([100.0, 106.0])
