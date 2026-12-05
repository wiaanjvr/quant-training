# Explore: reverse optimisation and one Black-Litterman view. Nothing here is graded.
import numpy as np
import pandas as pd

long, short, q = "QLN", "BWS", 0.03     # the view: long beats short by q a year (short = None for an absolute view)
confidence = 0.6
tau = 0.05
erp = 0.05

securities = pd.read_csv("securities.csv").set_index("ticker")
closes = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = closes * fx[securities.loc[closes.columns, "currency"]].to_numpy()
shares = pd.read_csv("fundamentals.csv").query("fiscal_year == 2025").set_index("ticker")["shares_m"]
tickers = list(usd.columns)

caps = usd.iloc[-1] * shares.reindex(tickers)
w_mkt = (caps / caps.sum()).to_numpy()
S = usd.pct_change().iloc[1:].cov().to_numpy() * 252
delta = erp / (w_mkt @ S @ w_mkt)
pi = delta * S @ w_mkt
print(f"delta {delta:.3f}; implied excess returns from {pi.min():.2%} to {pi.max():.2%}")

p = np.zeros(len(tickers))
p[tickers.index(long)] = 1.0
if short:
    p[tickers.index(short)] = -1.0
omega = (1 - confidence) / confidence * p @ (tau * S) @ p
mu = pi + tau * S @ p * (q - p @ pi) / (p @ (tau * S) @ p + omega)
w_bl = np.linalg.solve(delta * S, mu)
for t in [long] + ([short] if short else []):
    i = tickers.index(t)
    print(f"{t}: implied {pi[i]:.2%} -> posterior {mu[i]:.2%}; weight {w_mkt[i]:.2%} -> {w_bl[i]:.2%}")
others = [i for i, t in enumerate(tickers) if t not in (long, short)]
print(f"largest change in any other weight: {np.abs(w_bl - w_mkt)[others].max():.1e}")
