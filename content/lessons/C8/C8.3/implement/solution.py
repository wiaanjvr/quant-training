"""The firm's founder score: the family stake, winsorised and z-scored within sector, on each date."""
import pandas as pd


def founder_score(panel):
    """Within-sector z-score (ddof=1) of the family stake winsorised at each date's 1st and 99th percentiles."""
    fam = panel[panel["founder_stake"] > 0].copy()
    fam["w"] = fam.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
    g = fam.groupby(["date", "sector"])["w"]
    fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
    out = fam.loc[fam["score"].notna(), ["date", "company_id", "score"]]
    return out.sort_values(["date", "company_id"]).reset_index(drop=True)


panel = pd.read_parquet("founder_panel.parquet")
scores = founder_score(panel)
day = scores[scores["date"] == "2024-06-28"]
best = day.loc[day["score"].idxmax(), "company_id"]
ticker = panel.loc[panel["company_id"] == best, "ticker"].iloc[0]
print(f"28 June 2024: {len(day)} companies scored; highest score {ticker} ({day['score'].max():.2f})")
