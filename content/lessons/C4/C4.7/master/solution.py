import numpy as np
import pandas as pd


def attribute_outperformance(fund_returns, market_returns, risk_free):
    """Split a fund's average outperformance of its market into Jensen's alpha and the part beta explains."""
    data = pd.concat([fund_returns, market_returns, risk_free], axis=1).dropna()
    fund, market, rf = (data.iloc[:, k].to_numpy(float) for k in range(3))
    y, x = fund - rf, market - rf
    X = np.column_stack([np.ones(len(x)), x])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    inv = np.linalg.inv(X.T @ X)
    white = np.sqrt(np.diag(inv @ ((X * residuals[:, None]).T @ (X * residuals[:, None])) @ inv))
    return {
        "outperformance": 252 * (fund - market).mean(),
        "alpha": 252 * coef[0],
        "alpha_se": 252 * white[0],
        "beta": coef[1],
        "beta_se": white[1],
        "market_part": (coef[1] - 1) * 252 * x.mean(),
        "n": len(y),
    }


corvid = pd.read_csv("corvid_nav.csv", parse_dates=["date"]).set_index("date")["nav"]
market = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
curves = pd.read_csv("yield_curves.csv", parse_dates=["date"])
rf = curves[(curves["currency"] == "USD") & (curves["tenor"] == "3M")].set_index("date")["yield"] / 252

split = attribute_outperformance(corvid.pct_change(), market.pct_change(), rf)
print({key: round(float(value), 4) for key, value in split.items()})

FINDINGS = {
    "outperformance": float(split["outperformance"]),
    "alpha": float(split["alpha"]),
    "alpha_se": float(split["alpha_se"]),
    "alpha_t": float(split["alpha"] / split["alpha_se"]),
    "beta": float(split["beta"]),
    "beta_se": float(split["beta_se"]),
    "market_part": float(split["market_part"]),
    "verdict": "market exposure",
    "explanation": "Corvid moves about 1.6 times as much as the market, and since its launch the market beat cash by "
                   "6.6% a year; that extra exposure explains all of its 4.0% lead. The alpha left over is "
                   "indistinguishable from zero, so the outperformance is market risk, available far more cheaply.",
}
