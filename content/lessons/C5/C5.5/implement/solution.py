import numpy as np
import pandas as pd


def market_weights(usd_closes, shares):
    """Market-capitalisation weights from USD closes and shares in issue."""
    caps = usd_closes * shares.reindex(usd_closes.index)
    return caps / caps.sum()


def equilibrium(cov, w_mkt, erp=0.05):
    """(delta, pi): the risk aversion that makes the market optimal and the implied excess returns."""
    S = cov.loc[w_mkt.index, w_mkt.index].to_numpy(dtype=float)
    w = w_mkt.to_numpy(dtype=float)
    delta = erp / (w @ S @ w)
    return float(delta), pd.Series(delta * S @ w, index=w_mkt.index)


def posterior(pi, cov, P, Q, omega, tau=0.05):
    """Black-Litterman posterior mean in the update form (valid when Omega is singular)."""
    S = tau * cov.loc[pi.index, pi.index].to_numpy(dtype=float)
    Pm = P[pi.index].to_numpy(dtype=float)
    middle = np.linalg.solve(Pm @ S @ Pm.T + np.asarray(omega, dtype=float), np.asarray(Q, dtype=float) - Pm @ pi.to_numpy())
    return pd.Series(pi.to_numpy() + S @ Pm.T @ middle, index=pi.index)


def bl_weights(mu, cov, delta):
    """Unconstrained weights (delta Sigma)^-1 mu; the remainder is cash."""
    S = cov.loc[mu.index, mu.index].to_numpy(dtype=float)
    return pd.Series(np.linalg.solve(delta * S, mu.to_numpy(dtype=float)), index=mu.index)


securities = pd.read_csv("securities.csv").set_index("ticker")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = closes * fx[securities.loc[closes.columns, "currency"]].to_numpy()
shares = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
cov = usd.pct_change().iloc[1:].cov() * 252
w_mkt = market_weights(usd.iloc[-1], shares)
delta, pi = equilibrium(cov, w_mkt)
print(f"delta {delta:.4f}", pi[["SBT", "PNF"]].round(4).to_dict(), w_mkt[["PNF", "SBT"]].round(4).to_dict())
