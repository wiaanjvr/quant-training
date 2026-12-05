import math


def average_and_compound(monthly_returns):
    """The arithmetic annual return, the compound annual return, and the gap between them."""
    arithmetic = 12 * sum(monthly_returns) / len(monthly_returns)
    growth = math.prod(1 + r for r in monthly_returns)
    compound = growth ** (12 / len(monthly_returns)) - 1
    return {"arithmetic": arithmetic, "compound": compound, "drag": arithmetic - compound}
