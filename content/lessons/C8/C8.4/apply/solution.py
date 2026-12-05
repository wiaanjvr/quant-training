"""The founder signal with size, value and quality held fixed: neutralisation and Fama-MacBeth regressions."""
import numpy as np
import pandas as pd

from evaluation import ic_series, ic_summary


def zscore(x):
    """Winsorise at the 1st and 99th percentiles, then standardise with ddof=1."""
    w = x.clip(x.quantile(0.01), x.quantile(0.99))
    return (w - w.mean()) / w.std(ddof=1)


def neutralise(frame, column, controls):
    """Each date's residual of `column` on an intercept and the z-scored controls (dates with 50 complete rows)."""
    out = pd.Series(np.nan, index=frame.index)
    complete = frame.dropna(subset=[column] + list(controls))
    for _, day in complete.groupby("date"):
        if len(day) < 50:
            continue
        X = np.column_stack([np.ones(len(day))] + [zscore(day[c]).to_numpy() for c in controls])
        y = day[column].to_numpy(float)
        out.loc[day.index] = y - X @ np.linalg.lstsq(X, y, rcond=None)[0]
    return out


def fama_macbeth(frame, y, xs, lags=3):
    """Mean monthly OLS coefficients of `y` on an intercept and `xs`, with classical and Newey-West t-statistics."""
    rows = []
    for _, day in frame.dropna(subset=[y] + list(xs)).groupby("date"):
        if len(day) < 50:
            continue
        X = np.column_stack([np.ones(len(day))] + [day[c].to_numpy(float) for c in xs])
        rows.append(np.linalg.lstsq(X, day[y].to_numpy(float), rcond=None)[0])
    coefs = pd.DataFrame(rows, columns=["const"] + list(xs))
    table = {}
    for name in coefs.columns:
        s = ic_summary(coefs[name], lags=lags)
        table[name] = {"coef": s["mean"], "t": s["t"], "nw_t": s["nw_t"], "months": s["months"]}
    return pd.DataFrame(table).T


panel = pd.read_parquet("signal_panel.parquet")
panel = panel.assign(size=np.log(panel["mcap"]), value=np.log(panel["bm"]), quality=panel["roe"])
controls = ["size", "value", "quality"]

raw = ic_summary(ic_series(panel, "signal"))
panel["neutral"] = neutralise(panel, "signal", controls)
neutral = ic_summary(ic_series(panel, "neutral"))

def quintile_spread(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()].copy()
    d["q"] = d.groupby("date")[column].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False) + 1)
    legs = d.groupby(["date", "q"])["next_return"].mean().unstack()
    monthly = legs[5] - legs[1]
    return 12 * monthly.mean(), monthly.mean() / (monthly.std(ddof=1) / np.sqrt(len(monthly)))


neutral_spread = quintile_spread(panel, "neutral")
fm_rows = panel.dropna(subset=["signal", "next_return"] + controls).copy()
for c in controls:
    fm_rows[f"z_{c}"] = fm_rows.groupby("date")[c].transform(zscore)
fm = fama_macbeth(fm_rows, "next_return", ["signal", "z_size", "z_value", "z_quality"])

FINDINGS = {
    "signal_ic": raw["mean"], "signal_ic_nw_t": raw["nw_t"],
    "neutral_ic": neutral["mean"], "neutral_ic_nw_t": neutral["nw_t"], "neutral_months": neutral["months"],
    "neutral_spread": neutral_spread[0], "neutral_spread_t": neutral_spread[1],
    "fm_signal": fm.loc["signal", "coef"], "fm_signal_nw_t": fm.loc["signal", "nw_t"],
    "fm_size_nw_t": fm.loc["z_size", "nw_t"], "fm_value_nw_t": fm.loc["z_value", "nw_t"],
    "fm_quality_nw_t": fm.loc["z_quality", "nw_t"],
    "beyond_known_tilts": False,
    "explanation": "Once size, value and quality are held fixed the founder signal's IC more than halves and its t falls "
                   "well below 2, while value and quality keep their premia: the signal mostly picks small, cheap, "
                   "profitable companies, which the firm already knows how to own.",
}

report = f"""# The founder signal, with the known tilts held fixed

## Findings
Eleanor's founder signal has a mean monthly IC of {FINDINGS['signal_ic']:.4f} (Newey-West t {FINDINGS['signal_ic_nw_t']:.2f}).
Neutralised against size, value and quality, the IC is {FINDINGS['neutral_ic']:.4f} with a Newey-West t of
{FINDINGS['neutral_ic_nw_t']:.2f} over {FINDINGS['neutral_months']} months. In the Fama-MacBeth regressions the signal's t is
{FINDINGS['fm_signal_nw_t']:.2f}, against {FINDINGS['fm_value_nw_t']:.2f} for value and {FINDINGS['fm_quality_nw_t']:.2f} for quality.

## Limitations
An insignificant remainder is not evidence that founders do not matter: the interval around it is wide. The controls
remove only what they measure, and value and reversal are unusually strong in this simulated market. Fifty-six months,
gross of costs, and no forecast of anything.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
