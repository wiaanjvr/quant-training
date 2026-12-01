# Explore: estimators across many samples. Nothing here is graded.
import numpy as np
import pandas as pd

levels = pd.read_csv("index.csv", index_col="date")["level"].to_numpy()
returns = levels[1:] / levels[:-1] - 1          # 782 daily returns: treated here as the whole population
sigma = returns.std()                           # the population's own sd: ddof=0, nothing is being estimated

rng = np.random.default_rng(20261201)
n, trials = 21, 20_000
samples = rng.choice(returns, size=(trials, n)) # one sample of n days per row, drawn with replacement
means = samples.mean(axis=1)

print(f"population mean {returns.mean():.6f}; average of {trials:,} sample means {means.mean():.6f}")
print(f"standard error of the mean: simulated {means.std(ddof=1):.6f}, sigma / sqrt(n) {sigma / np.sqrt(n):.6f}")

# A no-skill fund industry: 1% fees, 5% tracking error, closed when the cumulative shortfall passes the limit
closure = -0.10
active = -0.01 + 0.05 * rng.standard_normal((10_000, 10))
alive = (active.cumsum(axis=1) >= closure).all(axis=1)
print(f"{alive.mean():.0%} of funds survive; every fund's expected active return is -0.0100 a year")
