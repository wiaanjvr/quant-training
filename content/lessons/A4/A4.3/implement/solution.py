import pytest


# The firm's function, as it stood on Monday. Leave it as it is and write its tests underneath.
def total_return(start_price, end_price, dividends=0.0):
    """Total return over a holding period, as a decimal (0.07 means 7%).

    Counts the change in price and the dividends per share received during the period.
    Raises ValueError if start_price is not positive or if dividends is negative.
    """
    if start_price <= 0:
        raise ValueError("start_price must be positive")
    if dividends < 0:
        raise ValueError("dividends cannot be negative")
    return (end_price + dividends) / start_price - 1


def test_price_change_and_dividend_are_both_counted():
    # arrange
    start_price, end_price, dividends = 100.0, 104.0, 3.0
    # act
    result = total_return(start_price, end_price, dividends)
    # assert: (104 + 3) / 100 - 1, worked out by hand
    assert result == pytest.approx(0.07)


def test_a_loss_is_negative():
    # (60 + 0) / 80 - 1: measured against the starting price, not the ending one
    assert total_return(80.0, 60.0, 0.0) == pytest.approx(-0.25)


def test_result_is_not_rounded():
    # 4 / 3 - 1 is 0.3333...: an answer rounded to two decimal places would be 0.33
    assert total_return(3.0, 4.0) == pytest.approx(1 / 3)


def test_a_dividend_of_zero_is_allowed():
    assert total_return(50.0, 55.0, 0.0) == pytest.approx(0.10)


def test_zero_start_price_is_refused():
    with pytest.raises(ValueError):
        total_return(0.0, 104.0, 3.0)


def test_negative_dividend_is_refused():
    with pytest.raises(ValueError):
        total_return(100.0, 104.0, -3.0)
