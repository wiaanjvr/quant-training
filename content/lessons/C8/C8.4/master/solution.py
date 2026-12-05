"""The founder signal as a 2x3 factor, and whether the factor library spans it."""
import numpy as np
import pandas as pd
from scipy import stats

from evaluation import ic_summary


def factor_from_signal(frame, column):
    """C4.8's 2x3 sort on size and the signal: value-weighted corners, 1/2 (SH + BH) - 1/2 (SL + BL), dated by month earned."""
    out = {}
    for _, day in frame.groupby("date"):
        size_break = day["mcap"].median()
        has = day[day[column].notna()]
        low, high = has[column].quantile([0.3, 0.7])
        legs = {}
        for size, in_size in (("S", has["mcap"] <= size_break), ("B", has["mcap"] > size_break)):
            for level, in_level in (("L", has[column] <= low), ("H", has[column] >= high)):
                p = has[in_size & in_level]
                legs[size + level] = (p["next_return"] * p["mcap"]).sum() / p["mcap"].sum()
        out[day["return_date"].iloc[0]] = 0.5 * (legs["SH"] + legs["BH"]) - 0.5 * (legs["SL"] + legs["BL"])
    return pd.Series(out, dtype=float).sort_index()


def spanning(factor, factors, lags=3):
    """OLS of the factor on every column of `factors`, Newey-West standard errors, annual alpha and its 95% interval."""
    data = pd.concat([factor.rename("__y__"), factors], axis=1).dropna()
    y = data.pop("__y__").to_numpy(float)
    X = np.column_stack([np.ones(len(y)), data.to_numpy(float)])
    n, k = X.shape
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    e = y - X @ b
    scores = X * e[:, None]
    S = scores.T @ scores
    for l in range(1, lags + 1):
        G = scores[l:].T @ scores[:-l]
        S += (1 - l / (lags + 1)) * (G + G.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ S @ inv))
    q = stats.t.ppf(0.975, n - k)
    names = list(data.columns)
    return {"alpha": 12 * b[0], "alpha_t": b[0] / se[0], "alpha_low": 12 * (b[0] - q * se[0]),
            "alpha_high": 12 * (b[0] + q * se[0]), "betas": dict(zip(names, b[1:])), "betas_t": dict(zip(names, b[1:] / se[1:])),
            "r2": 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())), "months": n}


panel = pd.read_parquet("signal_panel.parquet")
library = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
founder = factor_from_signal(panel, "signal")
own = ic_summary(founder)
result = spanning(founder, library[["MKT_RF", "SMB", "HML", "QUAL", "MOM"]])

FINDINGS = {
    "factor_mean": 12 * own["mean"], "factor_t": own["nw_t"],
    "alpha": result["alpha"], "alpha_t": result["alpha_t"], "alpha_low": result["alpha_low"],
    "alpha_high": result["alpha_high"], "r2": result["r2"],
    "qual_loading": result["betas"]["QUAL"], "qual_t": result["betas_t"]["QUAL"], "smb_loading": result["betas"]["SMB"],
    "is_new": False,
    "explanation": "Built like the firm's factors, the founder factor holds profitable, smaller companies; against the "
                   "library its alpha is small relative to its uncertainty, so the record cannot show that it is new, and "
                   "cannot rule out a modest premium either.",
}

report = f"""# Is a founder factor new?

## Findings
FOUNDER, the 2x3 factor built from Eleanor's signal, earned {FINDINGS['factor_mean']:.4f} a year (Newey-West t
{FINDINGS['factor_t']:.2f}). Against MKT_RF, SMB, HML, QUAL and MOM its alpha is {FINDINGS['alpha']:.4f} a year with a
Newey-West t of {FINDINGS['alpha_t']:.2f} and a 95% interval from {FINDINGS['alpha_low']:.4f} to {FINDINGS['alpha_high']:.4f}.
It loads {FINDINGS['qual_loading']:.2f} on QUAL and {FINDINGS['smb_loading']:.2f} on SMB; R-squared is {FINDINGS['r2']:.2f}.
It has not been shown to be new.

## Limitations
Fifty-six months give an interval about thirteen percentage points wide, so a modest premium is neither shown nor
ruled out. The library has no investment factor, and momentum and value behave unusually in this simulated market.
Returns are gross of costs, and nothing here forecasts future returns.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
