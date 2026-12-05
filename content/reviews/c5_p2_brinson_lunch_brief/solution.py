import numpy as np


def quick_brinson(portfolio_weights, benchmark_weights, portfolio_returns, benchmark_returns):
    """Total allocation, selection and interaction across one set of sector sleeves."""
    wp = np.asarray(portfolio_weights, dtype=float)
    wb = np.asarray(benchmark_weights, dtype=float)
    rp = np.asarray(portfolio_returns, dtype=float)
    rb = np.asarray(benchmark_returns, dtype=float)
    benchmark_total = float(wb @ rb)
    weight_gap = wp - wb
    return_gap = rp - rb
    return {
        "allocation": float(np.sum(weight_gap * (rb - benchmark_total))),
        "selection": float(np.sum(wb * return_gap)),
        "interaction": float(np.sum(weight_gap * return_gap)),
    }


print(
    quick_brinson(
        np.array([0.6, 0.4]),
        np.array([0.5, 0.5]),
        np.array([0.04, -0.01]),
        np.array([0.03, 0.0]),
    )
)
