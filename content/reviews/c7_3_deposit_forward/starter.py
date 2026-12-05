import math


def implied_forward(zero_1, t1, zero_2, t2):
    """Continuously compounded forward rate from t1 to t2 implied by two zero rates."""
    pass


def annual_equivalent(rate):
    """Annually compounded rate equivalent to a continuously compounded rate."""
    pass


print(implied_forward(0.034, 1, 0.0354, 2), annual_equivalent(implied_forward(0.034, 1, 0.0354, 2)))
