import numpy as np
import pandas as pd


def sharpe_ratio(excess):
    values = np.asarray(excess, dtype=float)
    return float(values.mean() / values.std(ddof=1) * np.sqrt(252))


def sortino_ratio(excess):
    values = np.asarray(excess, dtype=float)
    return float(values.mean() / np.sqrt(np.mean(np.minimum(values, 0.0) ** 2)) * np.sqrt(252))


def sharpe_standard_error(excess):
    values = np.asarray(excess, dtype=float)
    daily = values.mean() / values.std(ddof=1)
    return float(np.sqrt(252) * np.sqrt((1 + daily**2 / 2) / len(values)))


def scorecard(nav, index, yields):
    """Every ratio in the firm's definitions, one row per manager."""
    returns = nav.pct_change().iloc[1:]
    bench = index.pct_change().reindex(returns.index)
    rf = yields.reindex(returns.index) / 252
    market_excess = (bench - rf).to_numpy()
    rows = {}
    for manager in returns.columns:
        r = returns[manager]
        excess = (r - rf).to_numpy()
        active = (r - bench).to_numpy()
        beta = np.cov(excess, market_excess, ddof=1)[0, 1] / np.var(market_excess, ddof=1)
        sharpe, se = sharpe_ratio(excess), sharpe_standard_error(excess)
        growth = (1 + r).prod()
        rows[manager] = {
            "annual_return": float(growth ** (252 / len(r)) - 1),
            "volatility": float(r.std() * np.sqrt(252)),
            "sharpe": sharpe, "sharpe_low": sharpe - 1.96 * se, "sharpe_high": sharpe + 1.96 * se,
            "sortino": sortino_ratio(excess),
            "beta": float(beta), "treynor": float(excess.mean() * 252 / beta),
            "tracking_error": float(active.std(ddof=1) * np.sqrt(252)),
            "information_ratio": float(active.mean() / active.std(ddof=1) * np.sqrt(252)),
            "tracking_difference": float(growth - (1 + bench).prod()),
            "max_drawdown": float((nav[manager] / nav[manager].cummax() - 1).min()),
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def bootstrap_sharpe_interval(excess, rng, n_boot=2000, block=21):
    """95% percentile interval of the annual Sharpe ratio from circular block-bootstrap resamples."""
    values = np.asarray(excess, dtype=float)
    n = len(values)
    starts = rng.integers(0, n, size=(n_boot, -(-n // block)))
    positions = ((starts[:, :, None] + np.arange(block)) % n).reshape(n_boot, -1)[:, :n]
    samples = values[positions]
    ratios = samples.mean(axis=1) / samples.std(axis=1, ddof=1) * np.sqrt(252)
    low, high = np.quantile(ratios, [0.025, 0.975])
    return float(low), float(high)


nav = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
yields = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
print(scorecard(nav, index, yields).round(4).T)
rng = np.random.default_rng(20270111)
for manager in nav.columns:
    excess = nav[manager].pct_change().iloc[1:] - yields.reindex(nav.index[1:]) / 252
    print(manager, np.round(bootstrap_sharpe_interval(excess, rng), 3))
