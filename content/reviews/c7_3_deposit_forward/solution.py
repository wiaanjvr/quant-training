import math


def implied_forward(zero_1, t1, zero_2, t2):
    """Continuously compounded forward rate from t1 to t2 implied by two zero rates."""
    return (zero_2 * t2 - zero_1 * t1) / (t2 - t1)


def annual_equivalent(rate):
    """Annually compounded rate equivalent to a continuously compounded rate."""
    return math.exp(rate) - 1


print(implied_forward(0.034, 1, 0.0354, 2), annual_equivalent(implied_forward(0.034, 1, 0.0354, 2)))
