"""The firm's reviewed strategy targets (C8.6 Apply: founder_targets, benchmark_targets; C8.7 Apply:
value_reversal_targets). Each returns a long DataFrame: date, company_id, weight."""
import numpy as np
import pandas as pd


def founder_targets(panel):
    """Top quintile of the founder score on each date, equal weights, in long format."""
    d = panel.loc[panel["score"].notna(), ["date", "company_id", "score"]].sort_values(["date", "company_id"], kind="stable")
    quintile = d.groupby("date")["score"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[quintile == 5]
    weight = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"], "company_id": top["company_id"], "weight": weight}).reset_index(drop=True)


def benchmark_targets(panel):
    """Every company in the universe on each date, equal weights, in long format."""
    d = panel[["date", "company_id"]].sort_values(["date", "company_id"], kind="stable")
    weight = 1.0 / d.groupby("date")["company_id"].transform("count")
    return d.assign(weight=weight).reset_index(drop=True)


def zscore(x):
    """Winsorise at the 1st and 99th percentiles, then standardise (ddof=1)."""
    x = x.clip(x.quantile(0.01), x.quantile(0.99))
    return (x - x.mean()) / x.std(ddof=1)


def value_reversal_targets(panel, returns):
    """Top fifth of z(ln bm) + z(-last month's return), equally weighted, in long format."""
    last = returns.stack().rename("last").rename_axis(["date", "company_id"]).reset_index()
    d = panel[["date", "company_id", "bm"]].merge(last, on=["date", "company_id"], how="left")
    d = d[(d["bm"] > 0) & d["last"].notna()].sort_values(["date", "company_id"], kind="stable")
    by_date = d.groupby("date")
    d["composite"] = by_date["bm"].transform(lambda b: zscore(np.log(b))) + by_date["last"].transform(lambda r: zscore(-r))
    quintile = d.groupby("date")["composite"].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    top = d[quintile == 5]
    weight = 1.0 / top.groupby("date")["company_id"].transform("count")
    return pd.DataFrame({"date": top["date"], "company_id": top["company_id"], "weight": weight}).reset_index(drop=True)
