import numpy as np


def model_portfolio(closes, weights, start_value):
    """Value paths of a model portfolio at every close: bought and held, and rebalanced daily.

    closes is a (T, n) array of closes in one currency; weights holds n non-negative target weights summing
    to one; start_value is invested at the first close. Returns {"buy_and_hold": (T,), "rebalanced": (T,)},
    both starting at start_value. Names with a weight of zero are ignored entirely. Raises ValueError for
    weights that do not fit the specification, or if a held name lacks a close above zero on any day.
    Neither closes nor weights is modified.
    """
    weights = np.asarray(weights, dtype=float)  # a list becomes an array; an array is left as it is
    if weights.ndim != 1 or len(weights) != closes.shape[1]:
        raise ValueError(f"expected one weight for each of the {closes.shape[1]} columns")
    if (weights < 0).any():
        raise ValueError("weights must not be negative")
    if not np.isclose(weights.sum(), 1.0, rtol=0, atol=1e-9):
        raise ValueError(f"weights sum to {weights.sum()}, not 1")

    held = weights > 0
    prices = closes[:, held]  # a mask selects a copy holding only the names the portfolio owns
    w = weights[held]
    if not (prices > 0).all():  # False for NaN as well as for zero or negative closes
        raise ValueError("a held name is missing a close above zero")

    # Bought and held: each allocation grows with its own share price, so the weights drift.
    buy_and_hold = start_value * (prices / prices[0] * w).sum(axis=1)

    # Rebalanced: every day starts at the target weights, so the day's return is the weighted sum.
    daily = ((prices[1:] / prices[:-1] - 1) * w).sum(axis=1)
    rebalanced = np.concatenate(([start_value], start_value * np.cumprod(1 + daily)))

    return {"buy_and_hold": buy_and_hold, "rebalanced": rebalanced}
