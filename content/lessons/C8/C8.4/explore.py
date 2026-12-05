# Explore: one signal evaluated several ways. Nothing here is graded.
import numpy as np
import pandas as pd

panel = pd.read_parquet("signal_panel.parquet")
factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")
dates = sorted(panel["date"].unique())


def ic_at(frame, column, horizon=1):
    """Monthly Spearman IC between `column` at t and the return of the single month ending `horizon` months later."""
    later = {d: dates[k + horizon - 1] for k, d in enumerate(dates) if k + horizon - 1 < len(dates)}
    returns = frame.set_index(["date", "company_id"])["next_return"]
    out = {}
    for d, day in frame[frame[column].notna()].groupby("date"):
        if d not in later:
            continue
        r = returns.reindex(pd.MultiIndex.from_arrays([[later[d]] * len(day), day["company_id"]])).to_numpy()
        ok = ~np.isnan(r)
        out[d] = pd.Series(day[column].to_numpy()[ok]).corr(pd.Series(r[ok]), method="spearman")
    return pd.Series(out)


ic = ic_at(panel, "signal")
print(f"signal: mean IC {ic.mean():.4f}, sd {ic.std():.4f}, t {ic.mean() / ic.std() * np.sqrt(len(ic)):.2f}, {len(ic)} months")
