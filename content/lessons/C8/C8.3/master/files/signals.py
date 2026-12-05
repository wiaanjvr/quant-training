"""The firm's reviewed signal functions (lesson C8.3, Implement)."""
import pandas as pd


def founder_score(panel):
    """Within-sector z-score (ddof=1) of the family stake winsorised at each date's 1st and 99th percentiles.

    Returns `date`, `company_id`, `score` for the scored family companies (sectors with at least five that date),
    sorted by date and company_id."""
    fam = panel[panel["founder_stake"] > 0].copy()
    fam["w"] = fam.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
    g = fam.groupby(["date", "sector"])["w"]
    fam["score"] = ((fam["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
    out = fam.loc[fam["score"].notna(), ["date", "company_id", "score"]]
    return out.sort_values(["date", "company_id"]).reset_index(drop=True)
