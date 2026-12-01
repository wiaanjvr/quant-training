import numpy as np


def equity_value(fcfe, cost_of_equity, terminal_growth):
    """Value of equity from a forecast of free cash flow to equity and a terminal value."""
    if cost_of_equity <= terminal_growth:
        raise ValueError("the cost of equity must be above terminal growth")
    flows = np.asarray(fcfe, dtype=float)
    k = np.arange(1, len(flows) + 1)
    pv = (flows / (1 + cost_of_equity) ** k).sum()
    terminal = flows[-1] * (1 + terminal_growth) / (cost_of_equity - terminal_growth)
    return float(pv + terminal / (1 + cost_of_equity) ** len(flows))
