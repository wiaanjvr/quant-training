import math


def standard_error(rate, n):
    """Standard error of a probability estimated from n independent simulated years: sqrt(p(1 - p) / n)."""
    return math.sqrt(rate * (1 - rate) / n)


def paths_for_relative_error(rate, relative):
    """Smallest n with standard_error(rate, n) <= relative x rate: n >= (1 - p) / (p relative^2)."""
    target = relative * rate
    n = max(1, math.ceil((1 - rate) / (rate * relative**2)))
    while n > 1 and standard_error(rate, n - 1) <= target:
        n -= 1
    while standard_error(rate, n) > target:
        n += 1
    return n


print(f"Standard error {standard_error(0.031, 2_000):.4f}; years for 10% precision {paths_for_relative_error(0.031, 0.10):,}")
