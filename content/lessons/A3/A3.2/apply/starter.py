import time

import numpy as np

from pricebook import load_prices
from tobias_notebook import drawdowns_loop


def drawdowns(closes):
    """Each column's drawdown from its running peak on every row, as decimals. Same shape as closes."""
    ...


def max_drawdowns(closes):
    """Each column's worst drawdown, shape (n,)."""
    ...


def simulate_paths(seed, paths, days, mean, vol):
    """Simulated value paths, shape (days + 1, paths), each starting at 1.0, reproducible from seed."""
    ...


def breach_share(values, limit):
    """The fraction of value paths (columns) whose worst drawdown is at or below limit."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_prices("prices.csv")

start = time.perf_counter()
expected = drawdowns_loop(closes)
loop_seconds = time.perf_counter() - start
print(f"Tobias's loop: {loop_seconds:.4f} seconds for an array of shape {expected.shape}")
