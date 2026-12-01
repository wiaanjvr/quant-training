import math


def annual_cost(q, spending, fee, rate):
    """Fees on spending / q top-ups a year plus the return missed on an average balance of q / 2."""
    ...


def cost_slope(q, spending, fee, rate):
    """d(annual_cost)/dq, exactly."""
    ...


def best_top_up(spending, fee, rate):
    """The top-up size where the slope is zero."""
    ...
