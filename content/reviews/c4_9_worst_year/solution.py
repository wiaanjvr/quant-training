import math


def worst_year(returns):
    """The deepest drawdown of the growth of 1, and the worst compounded twelve months."""
    value, peak, deepest = 1.0, 1.0, 0.0
    for r in returns:
        value *= 1 + r
        peak = max(peak, value)
        deepest = min(deepest, value / peak - 1)
    worst = min(math.prod(1 + r for r in returns[i:i + 12]) - 1 for i in range(len(returns) - 11))
    return {"max_drawdown": deepest, "worst_12m": worst}
