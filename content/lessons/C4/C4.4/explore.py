# Explore: how diversified are the Venters' 45 shares? Monthly returns in rand. Nothing here is graded.
import numpy as np
import pandas as pd

equal_weights = False          # True: hold the same 45 shares in equal amounts

holdings = pd.read_csv("venter_holdings.csv").set_index("ticker")
closes = pd.read_csv("zar_monthly_closes.csv", parse_dates=["date"]).set_index("date")
market = pd.read_csv("zar_market.csv", parse_dates=["date"]).set_index("date")["market"]

returns = closes.pct_change().iloc[1:]
w = holdings["value_zar"] / holdings["value_zar"].sum()
if equal_weights:
    w = pd.Series(1 / len(w), index=w.index)
w = w.reindex(returns.columns)

cov = returns.cov() * 12
portfolio = returns @ w
X = np.column_stack([np.ones(len(portfolio)), market.reindex(portfolio.index)])
(alpha, beta), *_ = np.linalg.lstsq(X, portfolio.to_numpy(), rcond=None)
residual = portfolio - X @ np.array([alpha, beta])

eigenvalues, vectors = np.linalg.eigh(cov.to_numpy())
shares = eigenvalues * (vectors.T @ w.to_numpy()) ** 2 / (w @ cov @ w)

print(f"volatility {np.sqrt(w @ cov @ w):.4f}   beta {beta:.3f}   R-squared {beta**2 * market.var() / portfolio.var():.3f}")
print(f"idiosyncratic volatility {residual.std() * np.sqrt(12):.4f}")
print(f"effective holdings {1 / (w**2).sum():.1f}   effective bets {1 / (shares**2).sum():.2f}")
print("value by sector:", (w.groupby(holdings["sector"]).sum().sort_values(ascending=False).round(3)).head(4).to_dict())
