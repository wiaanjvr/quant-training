import numpy as np

from pricebook import load_prices


def growth_of_100(closes):
    """Each close as a multiple of its ticker's first close, times 100. Shape (T, n), first row all 100."""
    # Tobias's loop: for every day t and ticker j, 100 * closes[t, j] / closes[0, j]
    return None


def portfolio_returns(returns, weights):
    """Each day's portfolio return, the weighted sum across tickers, for weights held fixed. Shape (T,)."""
    # Tobias's loop: for every day, add up weights[j] * returns[t, j] over the tickers
    return None


def compound(returns, start_value):
    """The value at the end of each period of start_value compounded at returns, down the first axis."""
    # Tobias's loop: value = start_value; for each return, value = value * (1 + r), recorded every period
    return None


def relative_to_average(returns):
    """Each return minus that day's average return across all tickers. Shape (T, n)."""
    return None


def simulate_returns(seed, days, mean, vol):
    """days simulated daily returns from a normal distribution, reproducible from seed."""
    return None


# Try your functions here. Run executes this file; Submit assesses the functions.
dates, tickers, closes = load_prices("prices.csv")
returns = closes[1:] / closes[:-1] - 1
print("closes", closes.shape, "| returns", returns.shape)
print(growth_of_100(closes))
