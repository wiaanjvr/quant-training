import numpy as np
import pandas as pd
from scipy import stats

from pit import book_to_market, market_cap
from screening import load


def factor_alpha(excess_returns, factors, lags=3):
    """Alpha and loadings of a monthly excess return on any set of factors, with Newey-West standard errors."""
    data = pd.concat([excess_returns.rename("__fund__"), factors], axis=1).dropna()
    y = data.pop("__fund__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    n, k = X.shape
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    residuals = y - X @ coef
    scores = X * residuals[:, None]
    meat = scores.T @ scores
    for lag in range(1, lags + 1):
        cross = scores[lag:].T @ scores[:-lag]
        meat += (1 - lag / (lags + 1)) * (cross + cross.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ meat @ inv))
    t = coef[0] / se[0]
    return {"alpha": 12 * coef[0], "alpha_se": 12 * se[0], "alpha_t": t, "alpha_p": 2 * stats.t.sf(abs(t), n - k),
            "betas": dict(zip(data.columns, coef[1:])), "r2": 1 - residuals @ residuals / ((y - y.mean()) ** 2).sum(),
            "n": n}


def holdings_percentile(holdings, characteristic):
    """The fund's weighted average percentile rank on a characteristic, averaged over its month ends."""
    ranks = characteristic.rank(axis=1, pct=True)
    per_month = []
    for date, rows in holdings.groupby("date"):
        r = ranks.loc[date].reindex(rows["company_id"]).to_numpy()
        per_month.append(np.average(r, weights=rows["weight"]))
    return float(np.mean(per_month))


factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
fund = pd.read_csv("wrenfield_returns.csv", parse_dates=["date"]).set_index("date")["return"]
holdings = pd.read_csv("wrenfield_holdings.csv", parse_dates=["date"])
excess = fund - factors["RF"]

capm = factor_alpha(excess, factors[["MKT_RF"]])
ff3 = factor_alpha(excess, factors[["MKT_RF", "SMB", "HML"]])
for label, fit in (("CAPM", capm), ("FF3", ff3)):
    print(f"{label}: alpha {fit['alpha']:.4f} (NW s.e. {fit['alpha_se']:.4f}, t {fit['alpha_t']:.2f}), "
          f"betas {({k: round(float(v), 3) for k, v in fit['betas'].items()})}, R-squared {fit['r2']:.3f}, {fit['n']} months")

companies, filings, closes, fx = load()
caps = market_cap(closes, filings)
bm = book_to_market(closes, filings, companies, fx)
size_pct, value_pct = holdings_percentile(holdings, caps), holdings_percentile(holdings, bm)
print(f"holdings: size percentile {size_pct:.3f}, value percentile {value_pct:.3f}")

FINDINGS = {
    "capm_alpha": capm["alpha"], "capm_alpha_t": capm["alpha_t"],
    "ff3_alpha": ff3["alpha"], "ff3_alpha_t": ff3["alpha_t"],
    "smb_beta": ff3["betas"]["SMB"], "hml_beta": ff3["betas"]["HML"],
    "size_percentile": size_pct, "value_percentile": value_pct,
    "verdict": "size and value",
    "explanation": "Wrenfield's CAPM alpha is the return to its size and value tilts: its holdings sit in the smallest "
                   "and cheapest part of the universe, its loadings on SMB and HML are large, and once those factors are "
                   "in the model the alpha left is indistinguishable from zero.",
}

report = f"""# Wrenfield Smaller Companies Fund: does its alpha survive?

## Findings

Against the CAPM, Wrenfield's alpha is {100 * capm['alpha']:.2f}% a year with a Newey-West t-statistic of
{capm['alpha_t']:.2f}. Against the market, size and value together it is {100 * ff3['alpha']:.2f}% with t = {ff3['alpha_t']:.2f}:
the loadings are {ff3['betas']['SMB']:.2f} on SMB and {ff3['betas']['HML']:.2f} on HML. The holdings agree: the fund's average percentile
rank is {size_pct:.2f} by size and {value_pct:.2f} by book-to-market, small and cheap.

## Limitations

The factors are the firm's own, built from one simulated universe over 66 months, and their premia have wide intervals.
A different factor model could move the alpha; this one was chosen before looking. An alpha indistinguishable from
zero is not proof that the manager adds nothing, and nothing here forecasts the fund's returns.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
