# This file is the new module. On Submit it is saved into the package as vh/risk.py
# and imported, the way Naledi's code will import it. On Run it is executed directly.


def period_returns(prices):
    """Simple returns between consecutive prices, as decimals: one fewer item than `prices`."""
    ...


def max_drawdown(prices):
    """Worst fall from a running peak, as a negative decimal; 0.0 if the price never fell."""
    ...


def risk_line(label, prices):
    """One line for a report: '<label>: max drawdown <percentage>'."""
    ...
