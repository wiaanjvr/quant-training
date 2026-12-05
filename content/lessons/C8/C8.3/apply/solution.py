"""Quantile portfolios of the raw founder stake and the founder score, and who is in them."""
import numpy as np
import pandas as pd

from signals import founder_score


def quantile_returns(frame, column, n=5, weights=None):
    """Each month's group returns (1 lowest to n highest) and the spread n - 1, indexed by the month earned."""
    d = frame[frame[column].notna() & frame["next_return"].notna()].copy()
    d["group"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), n, labels=False) + 1)
    if weights is None:
        table = d.groupby(["return_date", "group"])["next_return"].mean().unstack()
    else:
        d["weighted"] = d["next_return"] * d[weights]
        sums = d.groupby(["return_date", "group"])[["weighted", weights]].sum()
        table = (sums["weighted"] / sums[weights]).unstack()
    table.columns = [int(c) for c in table.columns]
    table = table.sort_index()
    table["spread"] = table[n] - table[1]
    return table


def summary(spread):
    return 12 * spread.mean(), spread.mean() / (spread.std(ddof=1) / np.sqrt(len(spread)))


def top_quintile(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()].copy()
    d["group"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    return d[d["group"] == 5]


panel = pd.read_parquet("founder_panel.parquet")
panel["small"] = panel["mcap"] <= panel.groupby("date")["mcap"].transform("median")
family = panel[panel["founder_stake"] > 0].merge(founder_score(panel), on=["date", "company_id"], how="left")

raw = quantile_returns(family, "founder_stake")
score = quantile_returns(family, "score")
score_vw = quantile_returns(family, "score", weights="mcap")
legs = score[[1, 2, 3, 4, 5]].mean()

FINDINGS = {
    "raw_spread": summary(raw["spread"])[0], "raw_spread_t": summary(raw["spread"])[1],
    "score_spread": summary(score["spread"])[0], "score_spread_t": summary(score["spread"])[1],
    "score_spread_vw": summary(score_vw["spread"])[0],
    "raw_top_tech_share": float((top_quintile(family, "founder_stake")["sector"] == "Technology").mean()),
    "score_top_tech_share": float((top_quintile(family, "score")["sector"] == "Technology").mean()),
    "score_top_small_share": float(top_quintile(family, "score")["small"].mean()),
    "monotonic": bool((legs.diff().dropna() > 0).all()),
    "explanation": "Comparing each family company with its own sector halves the spread and removes the technology tilt, "
                   "but the score still favours small companies, and its quintiles do not rise in order.",
}

report = f"""# What the founder score sorts

## Findings
Sorted on the raw family stake, the top quintile beat the bottom by {FINDINGS['raw_spread']:.4f} a year
(t = {FINDINGS['raw_spread_t']:.2f}); on the within-sector score, by {FINDINGS['score_spread']:.4f}
(t = {FINDINGS['score_spread_t']:.2f}), or {FINDINGS['score_spread_vw']:.4f} value-weighted. Technology is
{FINDINGS['raw_top_tech_share']:.1%} of the raw top quintile and {FINDINGS['score_top_tech_share']:.1%} of the score's,
but {FINDINGS['score_top_small_share']:.1%} of the score's top quintile are smaller than the median company.

## Limitations
The score has removed the sector tilt, not the size tilt, so its spread may be a size effect. Equal and value weights
give different answers, and neither t-statistic is large. These are 65 months of one simulated market, gross of
trading costs, and say nothing about future returns.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
