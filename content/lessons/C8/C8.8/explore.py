import numpy as np
import pandas as pd

panel = pd.read_parquet("research_panel.parquet")
# Monthly returns dated by the month in which they were earned; the row dated t is the month ending t.
returns = panel.pivot(index="return_date", columns="company_id", values="next_return")
last = returns.stack().rename("last").rename_axis(["date", "company_id"]).reset_index()
panel = panel.merge(last, on=["date", "company_id"], how="left")


def quintile_spread(frame, column):
    """Equal-weighted top fifth minus bottom fifth of `column` each date: (annual mean, t)."""
    d = frame[frame[column].notna()].sort_values(["date", "company_id"])
    q = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.assign(q=q).groupby(["return_date", "q"])["next_return"].mean().unstack()
    spread = legs[5] - legs[1]
    return 12 * spread.mean(), spread.mean() / spread.std(ddof=1) * np.sqrt(len(spread))


annual, t = quintile_spread(panel, "mom")
print(f"12-1 momentum, winners minus losers: {annual:.4f} a year, t {t:.2f}")
