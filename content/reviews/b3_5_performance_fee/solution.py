import numpy as np

RETURNS = [-0.10, 0.02, 0.08, 0.15, 0.30]
PROBS = [0.15, 0.25, 0.30, 0.20, 0.10]


def expected_fee(returns, probs, rate, hurdle):
    """Expected performance fee as a decimal of the money invested: LOTUS over the scenarios."""
    returns, probs = np.asarray(returns, dtype=float), np.asarray(probs, dtype=float)
    return float((rate * np.maximum(returns - hurdle, 0.0) * probs).sum())


def fee_at_average(returns, probs, rate, hurdle):
    """The fee in a year whose return equals the expected return."""
    mean_return = float((np.asarray(returns, dtype=float) * np.asarray(probs, dtype=float)).sum())
    return rate * max(mean_return - hurdle, 0.0)


print(f"Expected fee {expected_fee(RETURNS, PROBS, 0.2, 0.05):.4f}; fee at the average year {fee_at_average(RETURNS, PROBS, 0.2, 0.05):.4f}")
