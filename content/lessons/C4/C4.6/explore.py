# Explore: Wexcombe against Linden, risk-adjusted and adjusted for luck. Nothing here is graded.
import numpy as np
import pandas as pd

start = "2023-11-02"          # first return date in the window
use_risk_free = True          # False: pretend cash earns nothing

nav = pd.read_csv("managers.csv", parse_dates=["date"]).set_index("date")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
y3m = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"]

returns = nav.pct_change().iloc[1:].loc[start:]
market = index.pct_change().reindex(returns.index)
rf = (y3m / 252).reindex(returns.index) if use_risk_free else pd.Series(0.0, index=returns.index)
excess = returns.sub(rf, axis=0)
market_excess = market - rf
n = len(returns)

rows = {}
for fund in returns.columns:
    e = excess[fund]
    sharpe = e.mean() / e.std() * np.sqrt(252)
    downside = np.sqrt(np.mean(np.minimum(e, 0) ** 2))
    beta = e.cov(market_excess) / market_excess.var()
    active = returns[fund] - market
    se = np.sqrt((1 + (e.mean() / e.std()) ** 2 / 2) / n) * np.sqrt(252)
    rows[fund] = {"sharpe": sharpe, "standard_error": se, "sortino": e.mean() / downside * np.sqrt(252),
                  "treynor": e.mean() * 252 / beta, "information_ratio": active.mean() / active.std() * np.sqrt(252)}
table = pd.DataFrame(rows)
print(f"{n} daily returns from {returns.index[0].date()}")
print(table.round(3))

daily = excess.mean() / excess.std()
rho = excess["wexcombe"].corr(excess["linden"])
var_diff = (2 - 2 * rho + 0.5 * (daily.iloc[0] ** 2 + daily.iloc[1] ** 2 - 2 * daily.iloc[0] * daily.iloc[1] * rho**2)) / n
print(f"difference in Sharpe {table.loc['sharpe'].diff().iloc[-1] * -1:.3f}, standard error {np.sqrt(252 * var_diff):.3f}, correlation {rho:.2f}")
