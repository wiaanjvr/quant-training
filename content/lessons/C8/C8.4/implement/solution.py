"""Information coefficients, their summary with a robust t-statistic, and decay."""
import numpy as np
import pandas as pd


def ic_series(frame, column, horizon=1):
    """Monthly Spearman IC between `column` at each formation date and the return earned `horizon` months later."""
    dates = sorted(frame["date"].unique())
    returns = frame.set_index(["date", "company_id"])["next_return"]
    out = {}
    for k, date in enumerate(dates):
        if k + horizon - 1 >= len(dates):
            break
        day = frame[(frame["date"] == date) & frame[column].notna()]
        keys = pd.MultiIndex.from_arrays([[dates[k + horizon - 1]] * len(day), day["company_id"]])
        r = returns.reindex(keys).to_numpy()
        ok = ~np.isnan(r)
        if ok.sum() >= 2:
            out[date] = pd.Series(day[column].to_numpy()[ok]).corr(pd.Series(r[ok]), method="spearman")
    return pd.Series(out, dtype=float)


def ic_summary(ic, lags=3):
    """Mean, sd, ICIR, classical and Newey-West t of a Series of monthly ICs."""
    x = pd.Series(ic).dropna().to_numpy(float)
    n = len(x)
    mean, sd = x.mean(), x.std(ddof=1)
    e = x - mean
    var = e @ e / n + sum(2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n for l in range(1, lags + 1))
    return {"mean": mean, "sd": sd, "icir": mean / sd, "t": mean / (sd / np.sqrt(n)),
            "nw_t": mean / np.sqrt(var / n), "months": n}


panel = pd.read_parquet("signal_panel.parquet")
summary = ic_summary(ic_series(panel, "signal"))
print({k: round(float(v), 4) for k, v in summary.items()})
for h in (1, 3, 6, 12):
    print(f"Horizon {h:>2}: mean IC {ic_series(panel, 'signal', h).mean():.4f}")
