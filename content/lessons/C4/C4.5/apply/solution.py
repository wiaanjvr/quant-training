import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MODELS = {
    "cautious": {"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10},
    "income": {"MWEI": 0.40, "SGBE": 0.55, "KGLD": 0.05},
    "balanced": {"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10},
    "growth": {"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05},
    "flagship": {"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10},
}


def optimiser_inputs(nav, curves, funds):
    """Annual mean and covariance of daily NAV returns, and the mean USD 3M yield on the same dates."""
    returns = nav[funds].pct_change().iloc[1:]
    usd_3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
    return returns.mean() * 252, returns.cov() * 252, float(usd_3m.reindex(returns.index).mean())


def _sums(mu, cov):
    sigma = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    inv_ones = np.linalg.solve(sigma, np.ones(len(mu)))
    inv_mu = np.linalg.solve(sigma, mu.to_numpy(dtype=float))
    A, B, C = inv_ones.sum(), inv_mu.sum(), float(mu.to_numpy() @ inv_mu)
    return sigma, A, B, C, A * C - B**2


def frontier_volatility(mu, cov, target):
    """Volatility of the unconstrained frontier portfolio with expected return `target`."""
    _, A, B, C, D = _sums(mu, cov)
    return float(np.sqrt((A * target**2 - 2 * B * target + C) / D))


def model_positions(models, mu, cov, rf):
    """Each model's expected return, volatility, the frontier's volatility at that return, and Sharpe ratio."""
    sigma = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    rows = {}
    for name, weights in models.items():
        w = pd.Series(weights).reindex(mu.index).fillna(0.0).to_numpy()
        expected, vol = float(w @ mu.to_numpy()), float(np.sqrt(w @ sigma @ w))
        rows[name] = {"expected_return": expected, "volatility": vol,
                      "frontier_volatility": frontier_volatility(mu, cov, expected), "sharpe": (expected - rf) / vol}
    return pd.DataFrame.from_dict(rows, orient="index")


nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
mu, cov, rf = optimiser_inputs(nav, curves, ["MWEI", "HAEF", "SGBE", "KGLD"])
table = model_positions(MODELS, mu, cov, rf)
print(table.round(4))

sigma, A, B, C, D = _sums(mu, cov)
slope = float(np.sqrt((mu - rf) @ np.linalg.solve(sigma, (mu - rf).to_numpy())))
targets = np.linspace(B / A, 0.12, 60)
fig, ax = plt.subplots(figsize=(8, 5))
ax.plot([frontier_volatility(mu, cov, m) for m in targets], targets, label="efficient frontier")
ax.plot([0, 0.15], [rf, rf + slope * 0.15], linestyle="--", label="capital market line")
ax.scatter(table["volatility"], table["expected_return"], label="model portfolios")
for name, row in table.iterrows():
    ax.annotate(name, (row["volatility"], row["expected_return"]), textcoords="offset points", xytext=(5, 3))
ax.set_xlabel("Volatility (annual)")
ax.set_ylabel("Expected return (annual, from 2023-11 to 2026-10)")
ax.set_title("Four funds: frontier, capital market line and the five models")
ax.legend()
