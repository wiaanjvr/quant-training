import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, special, stats


def loo_log_likelihood(data, bandwidth):
    """Sum over the observations of the log of the KDE at each one, estimated from all the others."""
    x = np.asarray(data, dtype=float)
    n = len(x)
    log_kernel = -0.5 * ((x[:, None] - x[None, :]) / bandwidth) ** 2
    log_kernel -= np.log(bandwidth * np.sqrt(2 * np.pi))
    np.fill_diagonal(log_kernel, -np.inf)
    return float((special.logsumexp(log_kernel, axis=1) - np.log(n - 1)).sum())


def choose_bandwidth(data, candidates):
    """The candidate bandwidth with the largest leave-one-out log-likelihood."""
    candidates = np.asarray(candidates, dtype=float)
    scores = [loo_log_likelihood(data, h) for h in candidates]
    return float(candidates[int(np.argmax(scores))])


def kde(data, points, bandwidth):
    data, points = np.asarray(data, dtype=float), np.asarray(points, dtype=float)
    return stats.norm.pdf((points[:, None] - data[None, :]) / bandwidth).sum(axis=1) / (len(data) * bandwidth)


def kde_cdf(data, points, bandwidth):
    data, points = np.asarray(data, dtype=float), np.asarray(points, dtype=float)
    return stats.norm.cdf((points[:, None] - data[None, :]) / bandwidth).mean(axis=1)


def silverman_bandwidth(data):
    data = np.asarray(data, dtype=float)
    iqr = np.quantile(data, 0.75) - np.quantile(data, 0.25)
    return float(0.9 * min(data.std(ddof=1), iqr / 1.34) * len(data) ** -0.2)


prices = pd.read_csv("prices.csv", parse_dates=["date"])
holdings = pd.read_csv("holdings.csv")
book = holdings[holdings["account_id"] == "ACC0053"].set_index("ticker")["market_value"]
weights = book / book.sum()
closes = prices.pivot(index="date", columns="ticker", values="close")[weights.index]
okafor = (closes.pct_change().dropna() @ weights).to_numpy()

chosen = choose_bandwidth(okafor, np.linspace(0.0005, 0.006, 111))
rule = silverman_bandwidth(okafor)
quantile = optimize.brentq(lambda v: kde_cdf(okafor, [v], chosen)[0] - 0.01, -0.2, 0.2, xtol=1e-12)

grid = np.linspace(-0.06, 0.06, 1201)
fig, ax = plt.subplots()
ax.hist(okafor, bins=40, density=True, alpha=0.3, label="daily returns")
ax.plot(grid, kde(okafor, grid, chosen), label=f"KDE, bandwidth {chosen:.4f} (cross-validated)")
ax.set_title("Okafor Family Trust: distribution of daily returns, Nov 2023 to Oct 2026")
ax.set_xlabel("daily return")
ax.legend()

FINDINGS = {
    "silverman_h": rule,
    "cv_h": chosen,
    "p_worse_2pct": float(kde_cdf(okafor, [-0.02], chosen)[0]),
    "quantile_1pct": float(quantile),
    "empirical_p_worse_2pct": float(np.mean(okafor < -0.02)),
    "smoother_than_silverman": chosen > rule,
    "note": "The curve is the trust's last three years of daily returns, smoothed by an amount the data itself "
            "chose; it describes those years faithfully but says nothing reliable about days worse than any it saw.",
}
print(FINDINGS)
