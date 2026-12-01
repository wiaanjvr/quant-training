import numpy as np

ZIELINSKI = np.array([0.25, -0.12, 0.18, 0.31, -0.20, 0.09])


def average_return(returns):
    """Arithmetic mean of the yearly returns."""
    return float(np.mean(returns))


def compound_growth(returns):
    """The yearly rate that compounds the starting value into the ending one: the geometric mean growth."""
    returns = np.asarray(returns, dtype=float)
    return float(np.prod(1 + returns) ** (1 / len(returns)) - 1)


def drag(returns):
    """Average return less compound growth: never negative, by Jensen's inequality for the concave log."""
    return average_return(returns) - compound_growth(returns)


def drag_estimate(returns):
    """Second order: ln(1 + r) is about r - r^2/2, so growth is about the mean less half the variance."""
    return float(np.var(returns) / 2)


print(f"average {average_return(ZIELINSKI):.2%}, growth {compound_growth(ZIELINSKI):.2%}, "
      f"drag {drag(ZIELINSKI):.2%}, estimate {drag_estimate(ZIELINSKI):.2%}")
