import numpy as np

ZIELINSKI = np.array([0.25, -0.12, 0.18, 0.31, -0.20, 0.09])


def average_return(returns):
    """Arithmetic mean of the yearly returns."""
    ...


def compound_growth(returns):
    """The yearly rate that compounds the starting value into the ending one."""
    ...


def drag(returns):
    """Average return less compound growth."""
    ...


def drag_estimate(returns):
    """Half the variance of the returns (ddof=0)."""
    ...
