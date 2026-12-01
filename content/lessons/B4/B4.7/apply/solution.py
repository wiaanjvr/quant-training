import numpy as np
import pandas as pd
from scipy import stats


def market_model(asset_returns, market_returns):
    """Regression of an asset's daily returns on the market's, on the dates both have, annualised with 252."""
    pair = pd.concat([asset_returns, market_returns], axis=1).dropna()
    y, x = pair.iloc[:, 0].to_numpy(float), pair.iloc[:, 1].to_numpy(float)
    n = len(y)
    fit = stats.linregress(x, y)
    residuals = y - fit.intercept - fit.slope * x
    return {"alpha": 252 * fit.intercept, "alpha_se": 252 * fit.intercept_stderr, "beta": fit.slope,
            "beta_se": fit.stderr, "r2": fit.rvalue**2,
            "residual_vol": np.sqrt(residuals @ residuals / (n - 2)) * np.sqrt(252), "n": n}


def beta_table(prices, index_levels, securities):
    """Each share's regression beta on the index, its 95% t-interval, and whether the vendor's beta lies inside."""
    returns = prices.pivot(index="date", columns="ticker", values="close").sort_index().pct_change()
    market = index_levels.sort_index().pct_change()
    vendor = securities.set_index("ticker")["beta"]
    rows = {}
    for ticker in sorted(returns.columns):
        fit = market_model(returns[ticker], market)
        half = stats.t.ppf(0.975, fit["n"] - 2) * fit["beta_se"]
        low, high = fit["beta"] - half, fit["beta"] + half
        rows[ticker] = {"vendor_beta": vendor[ticker], "beta": fit["beta"], "beta_se": fit["beta_se"],
                        "low": low, "high": high, "vendor_inside": bool(low <= vendor[ticker] <= high)}
    return pd.DataFrame.from_dict(rows, orient="index")


funds = pd.read_csv("fund_prices.csv", parse_dates=["date"])
navs = funds.pivot(index="date", columns="fund_id", values="nav")
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
for fund in ("HAEF", "MWEF"):
    fit = market_model(navs[fund].pct_change(), index.pct_change())
    print(fund, {key: round(float(value), 4) for key, value in fit.items()})

prices = pd.read_csv("prices.csv", parse_dates=["date"])
table = beta_table(prices, index, pd.read_csv("securities.csv"))
print(f"vendor betas inside the 95% interval: {table['vendor_inside'].sum()} of {len(table)}; "
      f"average gap {(table['beta'] - table['vendor_beta']).mean():.3f}; "
      f"correlation {table['beta'].corr(table['vendor_beta']):.2f}")
