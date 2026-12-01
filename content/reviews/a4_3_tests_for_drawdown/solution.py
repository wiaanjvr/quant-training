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


def test_fall_is_measured_from_the_running_peak_and_survives_a_recovery():
    # peak 125, trough 100: 100 / 125 - 1. The later high of 130 does not undo it.
    assert max_drawdown([100.0, 125.0, 100.0, 130.0]) == pytest.approx(-0.20)


def test_a_trough_before_the_peak_is_not_paired_with_it():
    # the fall is 100 to 80; the later 120 is a new high, not the top of that fall
    assert max_drawdown([100.0, 80.0, 120.0]) == pytest.approx(-0.20)


def test_prices_that_never_fall_give_zero():
    assert max_drawdown([50.0, 55.0, 61.0]) == 0.0


def test_an_empty_list_is_refused():
    with pytest.raises(ValueError):
        max_drawdown([])
