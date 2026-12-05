# Explore: from a raw founder stake to a score, and the portfolios it sorts. Nothing here is graded.
import numpy as np
import pandas as pd

panel = pd.read_parquet("founder_panel.parquet")      # the research panel with the founder data in force (published)
fam = panel[panel["founder_stake"] > 0].copy()        # family companies only

# 1. winsorise on each date; 2. z-score within sector on each date (at least five companies)
fam["w"] = fam.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
g = fam.groupby(["date", "sector"])["w"]
fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)


def quintile_spread(frame, column, weights=None):
    """Top fifth minus bottom fifth of `column` each month, annualised (x12); equal-weighted unless `weights` names a column."""
    d = frame[frame[column].notna()].copy()
    d["q"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    if weights is None:
        legs = d.groupby(["date", "q"])["next_return"].mean().unstack()
    else:
        d["wr"] = d["next_return"] * d[weights]
        sums = d.groupby(["date", "q"])[["wr", weights]].sum()
        legs = (sums["wr"] / sums[weights]).unstack()
    monthly = legs[5] - legs[1]
    return 12 * monthly.mean(), monthly.mean() / monthly.std(ddof=1) * np.sqrt(len(monthly))


for column in ("founder_stake", "score"):
    spread, t = quintile_spread(fam, column)
    print(f"{column:>14}: quintile spread {spread:.4f} a year, t = {t:.2f}")

top_raw = fam[fam.groupby("date")["founder_stake"].transform(lambda s: s.rank(pct=True)) > 0.8]
tech_share_top_raw = (top_raw["sector"] == "Technology").mean()
print(f"Technology's share of the raw top fifth: {tech_share_top_raw:.3f}")
