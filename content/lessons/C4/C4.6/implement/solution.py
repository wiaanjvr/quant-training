import numpy as np
import pandas as pd


def excess_returns(returns, yields):
    """Daily returns less the same date's 3M yield divided by 252."""
    return returns - yields.reindex(returns.index) / 252


def sharpe_ratio(excess):
    """Annualised Sharpe ratio of daily excess returns (sample standard deviation)."""
    values = np.asarray(excess, dtype=float)
    return float(values.mean() / values.std(ddof=1) * np.sqrt(252))


def sortino_ratio(excess):
    """Annualised Sortino ratio: mean excess return over the downside deviation about zero, over all days."""
    values = np.asarray(excess, dtype=float)
    downside = np.sqrt(np.mean(np.minimum(values, 0.0) ** 2))
    return float(values.mean() / downside * np.sqrt(252))


def treynor_ratio(excess, market_excess):
    """Annual mean excess return per unit of beta (OLS slope with an intercept)."""
    values, market = np.asarray(excess, dtype=float), np.asarray(market_excess, dtype=float)
    beta = np.cov(values, market, ddof=1)[0, 1] / np.var(market, ddof=1)
    return float(values.mean() * 252 / beta)


def information_ratio(returns, benchmark):
    """(information ratio, tracking error) of daily active returns."""
    active = np.asarray(returns, dtype=float) - np.asarray(benchmark, dtype=float)
    spread = active.std(ddof=1)
    return float(active.mean() / spread * np.sqrt(252)), float(spread * np.sqrt(252))


def sharpe_standard_error(excess):
    """Standard error of the annual Sharpe ratio for independent normal returns (Lo, 2002)."""
    values = np.asarray(excess, dtype=float)
    daily = values.mean() / values.std(ddof=1)
    return float(np.sqrt(252) * np.sqrt((1 + daily**2 / 2) / len(values)))


nav = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
usd_3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]
for manager in ("wexcombe", "linden"):
    excess = excess_returns(nav[manager].pct_change().iloc[1:], usd_3m)
    print(f"{manager}: Sharpe {sharpe_ratio(excess):.3f}, standard error {sharpe_standard_error(excess):.3f}")
