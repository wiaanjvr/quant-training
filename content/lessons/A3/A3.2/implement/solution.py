import numpy as np

from pricebook import load_prices


def growth_of_100(closes):
    """Each close as a multiple of its ticker's first close, times 100. Shape (T, n), first row all 100."""
    return 100 * closes / closes[0]


def portfolio_returns(returns, weights):
    """Each day's portfolio return, the weighted sum across tickers, for weights held fixed. Shape (T,)."""
    return (returns * np.asarray(weights)).sum(axis=1)


def compound(returns, start_value):
    """The value at the end of each period of start_value compounded at returns, down the first axis."""
    return start_value * np.cumprod(1 + returns, axis=0)


def relative_to_average(returns):
    """Each return minus that day's average return across all tickers. Shape (T, n)."""
    return returns - returns.mean(axis=1, keepdims=True)


def simulate_returns(seed, days, mean, vol):
    """days simulated daily returns from a normal distribution, reproducible from seed."""
    rng = np.random.default_rng(seed)
    return rng.normal(mean, vol, size=days)


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_prices("prices.csv")
returns = closes[1:] / closes[:-1] - 1
equal = np.full(len(tickers), 1 / len(tickers))
print("Growth of 100 for ALD on the last day:", round(float(growth_of_100(closes)[-1, tickers.index("ALD")]), 2))
daily = portfolio_returns(returns, equal)
print("Equal-weighted, rebalanced daily, 1,000,000 becomes", round(float(compound(daily, 1_000_000)[-1]), 2))
print("Rows of relative_to_average average to", float(np.abs(relative_to_average(returns).mean(axis=1)).max()))
print("Simulated:", simulate_returns(2026, 3, 0.0003, 0.012))
