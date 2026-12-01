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


# Your tests: plain functions whose names start with test_ and which take no arguments.
