import numpy as np
import pandas as pd


def mad(x):
    """Median absolute deviation, scaled to the standard deviation for normal data."""
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def robust_beta(asset_returns, market_returns, k=1.345):
    """Huber regression of the asset on the market, by iteratively reweighted least squares, on the shared dates."""
    pair = pd.concat([asset_returns, market_returns], axis=1).dropna()
    y = pair.iloc[:, 0].to_numpy(float)
    X = np.column_stack([np.ones(len(pair)), pair.iloc[:, 1].to_numpy(float)])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    for _ in range(500):
        residuals = y - X @ coef
        scale = mad(residuals)
        weights = np.sqrt(np.minimum(1.0, k * scale / np.maximum(np.abs(residuals), 1e-300)))
        new = np.linalg.lstsq(X * weights[:, None], y * weights, rcond=None)[0]
        if np.max(np.abs(new - coef)) < 1e-14:
            coef = new
            break
        coef = new
    return {"alpha": float(coef[0]), "beta": float(coef[1])}


def ols_beta(asset_returns, market_returns):
    pair = pd.concat([asset_returns, market_returns], axis=1).dropna()
    X = np.column_stack([np.ones(len(pair)), pair.iloc[:, 1].to_numpy(float)])
    return float(np.linalg.lstsq(X, pair.iloc[:, 0].to_numpy(float), rcond=None)[0][1])


feed = pd.read_csv("prices_feed_with_gaps.csv", parse_dates=["date"])
feed_returns = feed.pivot(index="date", columns="ticker", values="close").pct_change(fill_method=None).iloc[1:]
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
prices = pd.read_csv("prices.csv", parse_dates=["date"])
clean = prices.pivot(index="date", columns="ticker", values="close").pct_change()

sbt_days = feed_returns["SBT"].dropna().index
gaps = {ticker: abs(ols_beta(feed_returns[ticker], market) - robust_beta(feed_returns[ticker], market)["beta"])
        for ticker in feed_returns.columns}
FINDINGS = {
    "sbt_ols_feed": ols_beta(feed_returns["SBT"], market),
    "sbt_ols_clean": ols_beta(clean["SBT"].loc[sbt_days], market),
    "sbt_robust_feed": robust_beta(feed_returns["SBT"], market)["beta"],
    "largest_gap": max(gaps, key=gaps.get),
    "note": "Compare least-squares and robust betas every night: a large gap flags a bad print to investigate before "
            "any beta is used, and the robust figure is a safety net, not a substitute for clean data.",
}
print(FINDINGS)
