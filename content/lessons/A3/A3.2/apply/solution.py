import time

import numpy as np

from pricebook import load_prices
from tobias_notebook import drawdowns_loop


def drawdowns(closes):
    """Each column's drawdown from its running peak on every row, as decimals. Same shape as closes."""
    return closes / np.maximum.accumulate(closes, axis=0) - 1


def max_drawdowns(closes):
    """Each column's worst drawdown, shape (n,)."""
    return drawdowns(closes).min(axis=0)


def simulate_paths(seed, paths, days, mean, vol):
    """Simulated value paths, shape (days + 1, paths), each starting at 1.0, reproducible from seed."""
    rng = np.random.default_rng(seed)
    returns = rng.normal(mean, vol, size=(days, paths))
    grown = np.cumprod(1 + returns, axis=0)
    return np.concatenate((np.ones((1, paths)), grown))


def breach_share(values, limit):
    """The fraction of value paths (columns) whose worst drawdown is at or below limit."""
    return float((max_drawdowns(values) <= limit).mean())


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_prices("prices.csv")
print("Same answers as the notebook:", np.allclose(drawdowns(closes), drawdowns_loop(closes)))

start = time.perf_counter()
drawdowns_loop(closes)
loop_seconds = time.perf_counter() - start
start = time.perf_counter()
drawdowns(closes)
vector_seconds = time.perf_counter() - start
print(f"Loop {loop_seconds:.4f} s, vectorised {vector_seconds:.5f} s")

worst = max_drawdowns(closes)
print("Breaching -0.30:", np.array(tickers)[worst <= -0.30].tolist())

values = simulate_paths(2026, 10_000, 261, 0.0003, 0.009)
print("Share of simulated years breaching -0.15:", breach_share(values, -0.15))
