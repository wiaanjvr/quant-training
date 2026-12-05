import math

import numpy as np
import pandas as pd
from scipy import stats


def family_returns(positions, prices, nav, bond_returns, fx_rates, base):
    """Each holding's daily return in the base currency on every date, and its value there today."""
    closes = prices.pivot(index="date", columns="ticker", values="close")
    navs = nav.pivot(index="date", columns="fund_id", values="nav")
    usd = fx_rates.pivot(index="date", columns="currency", values="usd_per_unit").assign(USD=1.0)
    in_base = usd.div(usd[base], axis=0)
    returns, values = {}, {}
    for p in positions.itertuples():
        if p.kind == "bond":
            move = in_base[p.currency].pct_change().reindex(bond_returns.index)
            returns[p.holding] = (1 + bond_returns[p.holding]) * (1 + move) - 1
            values[p.holding] = p.custodian_value
        else:
            level = (closes[p.holding] if p.kind == "share" else navs[p.holding]) * in_base[p.currency]
            returns[p.holding] = level.pct_change()
            values[p.holding] = p.quantity * level.iloc[-1]
    return pd.DataFrame(returns).dropna(), pd.Series(values)


def condition_figures(returns, weights, confidence=0.99):
    """One condition's 1-day figures from its days' returns: today's weights held constant."""
    w = weights.reindex(returns.columns)
    r = returns @ w
    q = np.quantile(r, 1 - confidence)
    cov = returns.cov()
    corr = returns.corr().to_numpy()
    return {"volatility": float(r.std() * np.sqrt(252)), "var_hist": float(-q), "es_hist": float(-r[r <= q].mean()),
            "var_param": float(stats.norm.ppf(confidence) * r.std()),
            "avg_correlation": float(corr[~np.eye(len(corr), dtype=bool)].mean()),
            "top_marginal": (cov @ w).idxmax()}


def crisis_covariance(stressed_returns):
    """The stressed days' volatilities with their correlations moved halfway to one (daily)."""
    sd = stressed_returns.std()
    corr = 0.5 * stressed_returns.corr() + 0.5
    return corr * np.outer(sd, sd)


def mc_var(weights, cov, confidence, n, rng, dist="t", nu=5):
    """1-day VaR and ES of a linear portfolio by simulation: normal, or multivariate t with one chi-square per scenario."""
    w = weights.reindex(cov.index).to_numpy(dtype=float)
    draws = rng.standard_normal((n, len(w))) @ np.linalg.cholesky(cov.to_numpy(dtype=float)).T
    if dist == "t":
        draws = draws * math.sqrt((nu - 2) / nu) / np.sqrt(rng.chisquare(nu, size=(n, 1)) / nu)
    pnl = draws @ w
    q = np.quantile(pnl, 1 - confidence)
    return {"var": float(-q), "es": float(-pnl[pnl <= q].mean())}


positions = pd.read_csv("bekker_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"])
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"])
bond_returns = pd.read_csv("bond_returns.csv", parse_dates=["date"]).set_index("date")
fx_rates = pd.read_csv("fx_rates.csv", parse_dates=["date"])
regime = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"]

returns, values = family_returns(positions, prices, nav, bond_returns, fx_rates, "ZAR")
weights = values / values.sum()
days = regime.reindex(returns.index)
calm = condition_figures(returns[days.eq("calm")], weights)
stressed_returns = returns[days.isin(["bear", "high_volatility"])]
stressed = condition_figures(stressed_returns, weights)
crisis = crisis_covariance(stressed_returns)
sigma = float(np.sqrt(weights.reindex(crisis.index) @ crisis @ weights.reindex(crisis.index)))
simulated = mc_var(weights, crisis, 0.99, 200_000, np.random.default_rng(20261201))

FINDINGS = {
    "value": float(values.sum()),
    "calm_volatility": calm["volatility"], "calm_var": calm["var_hist"],
    "stressed_volatility": stressed["volatility"], "stressed_var": stressed["var_hist"], "stressed_es": stressed["es_hist"],
    "stressed_var_param": stressed["var_param"],
    "crisis_volatility": sigma * np.sqrt(252), "crisis_var_param": float(stats.norm.ppf(0.99) * sigma),
    "crisis_var_t": simulated["var"], "crisis_es_t": simulated["es"],
    "stressed_top_marginal": stressed["top_marginal"],
}
for key, value in FINDINGS.items():
    print(f"{key:22s} {value:,.5f}" if isinstance(value, float) else f"{key:22s} {value}")
