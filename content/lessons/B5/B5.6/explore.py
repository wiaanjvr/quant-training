# Explore: one picture of a portfolio's daily returns. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

prices = pd.read_csv("prices.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv")

# The Okafor Family Trust's USD trust account: today's weights, applied to each past day's simple returns
book = holdings[holdings["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
weights = book / book.sum()
closes = prices.pivot(index="date", columns="ticker", values="close")[weights.index]
x = (closes.pct_change().dropna() @ weights).to_numpy()


def kde(data, points, h):
    """Gaussian kernel density estimate at each point, bandwidth h."""
    z = (np.asarray(points)[:, None] - np.asarray(data)[None, :]) / h
    return np.exp(-0.5 * z**2).sum(axis=1) / (len(data) * h * np.sqrt(2 * np.pi))


iqr = np.quantile(x, 0.75) - np.quantile(x, 0.25)
h = 0.9 * min(x.std(ddof=1), iqr / 1.34) * len(x) ** -0.2      # Silverman's rule
grid = np.linspace(x.min() - 0.02, x.max() + 0.02, 4001)
density = kde(x, grid, h)

fig, ax = plt.subplots()
ax.hist(x, bins=25, density=True, alpha=0.4, label="histogram, 25 bins")
ax.plot(grid, density, label=f"KDE, h = {h:.5f}")
ax.set_title("Okafor Family Trust: daily returns")
ax.legend()
print(f"{len(x)} days, Silverman's bandwidth {h:.5f}")
