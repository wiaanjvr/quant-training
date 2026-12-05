import numpy as np
import pandas as pd
from scipy import stats


def daily_risk_free(curves, currency):
    """The firm's daily risk-free return: the 3M yield of `currency` dated t, divided by 252."""
    rows = curves[(curves["currency"] == currency) & (curves["tenor"] == "3M")]
    return (rows.set_index("date")["yield"] / 252).sort_index()


def capm(asset_returns, market_returns, risk_free):
    """Jensen's alpha and beta from daily excess returns, with White (HC0) standard errors."""
    data = pd.concat([asset_returns, market_returns, risk_free], axis=1).dropna()
    y = (data.iloc[:, 0] - data.iloc[:, 2]).to_numpy(float)
    x = (data.iloc[:, 1] - data.iloc[:, 2]).to_numpy(float)
    n = len(y)
    X = np.column_stack([np.ones(n), x])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    inv = np.linalg.inv(X.T @ X)
    meat = (X * residuals[:, None]).T @ (X * residuals[:, None])
    white = np.sqrt(np.diag(inv @ meat @ inv))
    classical = np.sqrt(np.diag(residuals @ residuals / (n - 2) * inv))
    t = coef[0] / white[0]
    return {
        "alpha": 252 * coef[0],
        "alpha_se": 252 * white[0],
        "alpha_t": t,
        "alpha_p": 2 * stats.t.sf(abs(t), n - 2),
        "beta": coef[1],
        "beta_se": white[1],
        "beta_se_classical": classical[1],
        "r2": 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum(),
        "n": n,
    }


navs = pd.read_csv("fund_prices.csv", parse_dates=["date"]).pivot(index="date", columns="fund_id", values="nav")
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"].pct_change()
rf = daily_risk_free(pd.read_csv("yield_curves.csv", parse_dates=["date"]), "USD")

for fund in ["HAEF", "MWEF"]:
    fit = capm(navs[fund].pct_change(), market, rf)
    print(f"{fund}: alpha {fit['alpha']:+.4f} a year (White s.e. {fit['alpha_se']:.4f}, t {fit['alpha_t']:.2f}, "
          f"p {fit['alpha_p']:.3f}), beta {fit['beta']:.3f} (White s.e. {fit['beta_se']:.4f}, classical "
          f"{fit['beta_se_classical']:.4f}), R-squared {fit['r2']:.4f}, {fit['n']} days")
