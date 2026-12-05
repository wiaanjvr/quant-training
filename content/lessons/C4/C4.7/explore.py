# Explore: Corvid against the market. Nothing here is graded.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252
corvid = pd.read_csv("corvid_nav.csv", parse_dates=["date"]).set_index("date")["nav"]

data = pd.concat({"fund": corvid.pct_change(), "market": index.pct_change(), "rf": rf}, axis=1).dropna()
ex_p = (data["fund"] - data["rf"]).to_numpy()          # Corvid's daily excess returns
ex_m = (data["market"] - data["rf"]).to_numpy()        # the index's daily excess returns

X = np.column_stack([np.ones(len(ex_m)), ex_m])
(a, beta), *_ = np.linalg.lstsq(X, ex_p, rcond=None)
residuals = ex_p - X @ np.array([a, beta])
print(f"{len(ex_p)} days: Jensen's alpha {252 * a:.4f} a year, beta {beta:.3f}")

# The sixty shares: USD excess returns, each share's beta on the index and its mean excess return (annualised).
prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
currency = pd.read_csv("securities.csv").set_index("ticker")["currency"]
fx = pd.read_csv("fx_rates.csv", parse_dates=["date"]).pivot(index="date", columns="currency", values="usd_per_unit")
fx["USD"] = 1.0
usd = prices * fx.reindex(prices.index)[currency.reindex(prices.columns)].to_numpy()
share_ex = usd.pct_change().sub(rf, axis=0).dropna(how="all")
market_ex = (index.pct_change() - rf).reindex(share_ex.index)
table = pd.DataFrame({
    "beta": share_ex.apply(lambda col: col.cov(market_ex) / market_ex.var()),
    "mean_excess": 252 * share_ex.mean(),
})
print(table.describe().round(3))
