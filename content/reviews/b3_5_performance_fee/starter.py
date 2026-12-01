import numpy as np

RETURNS = [-0.10, 0.02, 0.08, 0.15, 0.30]
PROBS = [0.15, 0.25, 0.30, 0.20, 0.10]


def expected_fee(returns, probs, rate, hurdle):
    """Expected performance fee as a decimal of the money invested."""
    ...


def fee_at_average(returns, probs, rate, hurdle):
    """The fee in a year whose return equals the expected return."""
    ...
