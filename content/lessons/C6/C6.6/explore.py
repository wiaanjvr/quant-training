# Explore: where the Reyes-Montoya family's risk comes from, by holding and by factor. Nothing here is graded.
import numpy as np
import pandas as pd

use_model = False        # True: attribute with the factor model's covariance instead of the sample one
bump = None              # a holding's name: add 0.0001 of weight to it and recompute the volatility
days = "all"             # "all", "stress" (bear and high-volatility days) or "calm"
sell = []                # holdings to move entirely into SGBE

positions = pd.read_csv("reyes_montoya_positions.csv")
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
nav = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
usd = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
usd["USD"] = 1.0
factors = pd.read_csv("asset_factors_daily.csv", parse_dates=["date"]).set_index("date")[["EQUITY", "BOND", "GOLD"]]

# every holding's price in US dollars, then today's weights held constant
levels = pd.DataFrame({row.holding: (prices[row.holding] * usd[row.currency] if row.kind == "share" else nav[row.holding])
                       for row in positions.itertuples()})
values = levels.iloc[-1] * positions.set_index("holding")["quantity"]
weights = values / values.sum()
returns = levels.pct_change().iloc[1:]
if days != "all":
    regime = pd.read_csv("regimes.csv", parse_dates=["date"]).set_index("date")["regime"].reindex(returns.index)
    keep = regime.isin(["bear", "high_volatility"]) if days == "stress" else regime.eq("calm")
    returns = returns[keep]

# the factor model: OLS with an intercept for every holding at once
data = pd.concat([returns, factors], axis=1, join="inner")
X = np.column_stack([np.ones(len(data)), data[factors.columns]])
coef = np.linalg.lstsq(X, data[returns.columns].to_numpy(), rcond=None)[0]
B = pd.DataFrame(coef[1:].T, index=returns.columns, columns=factors.columns)
specific = pd.Series((data[returns.columns].to_numpy() - X @ coef).var(axis=0, ddof=1) * 252, index=returns.columns)
factor_cov = data[factors.columns].cov() * 252
model_cov = B @ factor_cov @ B.T + np.diag(specific)
sample_cov = returns.cov() * 252


def attribution(w, cov):
    sigma = float(np.sqrt(w @ cov @ w))
    marginal = cov @ w / sigma
    return sigma, pd.DataFrame({"weight": w, "marginal": marginal, "component": w * marginal, "share": w * marginal / sigma})


cov = model_cov if use_model else sample_cov
sigma, table = attribution(weights, cov)
print(f"{'model' if use_model else 'sample'} volatility {sigma:.2%} on {len(returns)} days "
      f"(the other: {attribution(weights, sample_cov if use_model else model_cov)[0]:.2%})")
print(table.sort_values("component", ascending=False).head(5).round(4).to_string())

exposures = B.T @ weights
sigma_m = float(np.sqrt(exposures @ factor_cov @ exposures + (weights ** 2 * specific).sum()))
by_factor = pd.concat([exposures * (factor_cov @ exposures) / sigma_m,
                       pd.Series({"specific": (weights ** 2 * specific).sum() / sigma_m})])
print("exposures", exposures.round(3).to_dict())
print("shares of the model's variance", (by_factor / sigma_m).round(4).to_dict())

if bump:
    w2 = weights.copy()
    w2[bump] += 0.0001
    print(f"{bump}: volatility moves by {float(np.sqrt(w2 @ cov @ w2)) - sigma:.7f}; 0.0001 x marginal = "
          f"{0.0001 * table.loc[bump, 'marginal']:.7f}")
if sell:
    w3 = weights.copy()
    for name in sell:
        w3["SGBE"] += w3[name]
        w3[name] = 0.0
    print(f"switch into SGBE: predicted {float(table['marginal'] @ (w3 - weights)):+.4f}, "
          f"recomputed {float(np.sqrt(w3 @ cov @ w3)) - sigma:+.4f}")
