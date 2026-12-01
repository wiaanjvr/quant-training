import numpy as np

rng = np.random.default_rng(20261130)
VALUES = 10_000_000 * np.exp(rng.normal(-0.004, 0.14, (5_000, 10)).sum(axis=1))   # ending values, today's money


def summarise_outcomes(values, floor):
    """Share below the floor with its Monte Carlo standard error, and the mean and median of the values."""
    values = np.asarray(values, dtype=float)
    p = float((values < floor).mean())
    return {"p_below": p, "standard_error": float(np.sqrt(p * (1 - p) / len(values))),
            "mean": float(values.mean()), "median": float(np.median(values))}


summary = summarise_outcomes(VALUES, 8_000_000)
print(f"Below GBP 8 million: {summary['p_below']:.1%} (standard error {summary['standard_error']:.1%}); "
      f"mean GBP {summary['mean']:,.0f}, median GBP {summary['median']:,.0f}")
