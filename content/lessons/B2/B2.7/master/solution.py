# Assessment: betas by stochastic descent.
import numpy as np
import pandas as pd

TICKERS = ["ABE", "ALD", "LDR", "OKG", "PNF", "TMH"]


def standardise(values):
    """(z, mean, sd) with the population standard deviation (ddof=0)."""
    values = np.asarray(values, dtype=float)
    mean, sd = values.mean(), values.std()
    return (values - mean) / sd, float(mean), float(sd)


def least_squares_line(x, y):
    """Closed-form (intercept, slope): where the gradient of the mean squared error is zero."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    slope = ((x - x.mean()) * (y - y.mean())).sum() / ((x - x.mean()) ** 2).sum()
    return float(y.mean() - slope * x.mean()), float(slope)


def sgd_line(x, y, learning_rate, momentum, batch_size, epochs, rng):
    """Mini-batch SGD with momentum on standardised data, shuffled each epoch with rng; returns (intercept, slope).

    Standardising makes the loss's Hessian twice the identity, so one learning rate suits both parameters."""
    z, mean_x, sd_x = standardise(x)
    t, mean_y, sd_y = standardise(y)
    params, velocity = np.zeros(2), np.zeros(2)
    for _ in range(epochs):
        order = rng.permutation(len(z))
        for start in range(0, len(z), batch_size):
            batch = order[start:start + batch_size]
            residuals = params[0] + params[1] * z[batch] - t[batch]
            gradient = np.array([2 * residuals.mean(), 2 * (residuals * z[batch]).mean()])
            velocity = momentum * velocity + gradient
            params = params - learning_rate * velocity
    slope = params[1] * sd_y / sd_x
    return float(mean_y + sd_y * params[0] - slope * mean_x), float(slope)


prices = pd.read_csv("prices.csv").pivot(index="date", columns="ticker", values="close")
index = pd.read_csv("index.csv").set_index("date")["level"]
stock_returns = prices.pct_change(fill_method=None).iloc[1:]
market = index.pct_change().iloc[1:].to_numpy()

BETAS, LS_BETAS = {}, {}
for ticker in TICKERS:
    y = stock_returns[ticker].to_numpy()
    BETAS[ticker] = sgd_line(market, y, 0.0005, 0.9, 32, 60, np.random.default_rng(20261201))[1]
    LS_BETAS[ticker] = least_squares_line(market, y)[1]
LARGEST_GAP = max(abs(BETAS[t] - LS_BETAS[t]) for t in TICKERS)

for ticker in TICKERS:
    print(f"{ticker}: SGD {BETAS[ticker]:.4f}, least squares {LS_BETAS[ticker]:.4f}")
print(f"Largest gap {LARGEST_GAP:.4f}")
