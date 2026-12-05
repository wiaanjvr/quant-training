import numpy as np


def log_returns(prices):
    """Log returns ln(P_t / P_t-1), indexed by the date each return ends on, named "log_return"."""
    return np.log(prices).diff().iloc[1:].rename("log_return")


def average_returns(returns, periods_per_year):
    """Annualised arithmetic mean, annualised compound (geometric) return, and the drag between them."""
    r = np.asarray(returns, dtype=float)
    arithmetic = r.mean() * periods_per_year
    geometric = np.prod(1 + r) ** (periods_per_year / len(r)) - 1
    return {"arithmetic": float(arithmetic), "geometric": float(geometric), "drag": float(arithmetic - geometric)}


def time_weighted_return(values, flows):
    """Cumulative TWR: flows arrive at the close and earn nothing that day; the first flow opens the account."""
    factors = (values - flows) / values.shift(1)
    return float(factors.iloc[1:].prod() - 1)


ferrand = average_returns([0.28, -0.16, 0.24, -0.05, 0.19], 1)
print({name: round(value, 4) for name, value in ferrand.items()})
