"""The founder score among profitable family companies, built from raw inputs point in time."""
import numpy as np
import pandas as pd

from pit import founder_state


def latest_income(income, dates):
    """Each company's latest known quarter's net income on each date (C4.8's rule), as a long table."""
    parts = []
    for date in dates:
        known = income[income["published_on"] <= date].sort_values(["published_on", "filing_id"])
        versions = known.drop_duplicates(["company_id", "period_end"], keep="last")
        latest = versions.sort_values("period_end", kind="stable").drop_duplicates("company_id", keep="last")
        parts.append(latest.assign(date=date)[["date", "company_id", "net_income_m"]])
    return pd.concat(parts, ignore_index=True)


def founder_signal(panel, founders, income):
    """Section 3's founder score among family companies whose latest known quarter shows a profit."""
    base = founder_state(panel[["date", "company_id", "sector"]], founders)
    base = base.merge(latest_income(income, sorted(base["date"].unique())), on=["date", "company_id"], how="left")
    keep = base[(base["founder_stake"] > 0) & (base["net_income_m"] > 0)].copy()
    keep["w"] = keep.groupby("date")["founder_stake"].transform(lambda x: x.clip(x.quantile(0.01), x.quantile(0.99)))
    g = keep.groupby(["date", "sector"])["w"]
    keep["score"] = ((keep["w"] - g.transform("mean")) / g.transform("std")).where(g.transform("count") >= 5)
    out = keep.loc[keep["score"].notna(), ["date", "company_id", "score"]]
    return out.sort_values(["date", "company_id"]).reset_index(drop=True)


def ic_series(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()]
    return d.groupby("date").apply(lambda g: g[column].corr(g["next_return"], method="spearman"), include_groups=False)


def newey_west_t(x, lags=3):
    x = np.asarray(x, float)
    e = x - x.mean()
    n = len(x)
    var = e @ e / n + sum(2 * (1 - l / (lags + 1)) * (e[l:] @ e[:-l]) / n for l in range(1, lags + 1))
    return x.mean() / np.sqrt(var / n)


def quintile_spread(frame, column):
    d = frame[frame[column].notna() & frame["next_return"].notna()].copy()
    d["q"] = d.groupby("date")[column].transform(lambda s: pd.qcut(s.rank(method="first"), 5, labels=False) + 1)
    legs = d.groupby(["date", "q"])["next_return"].mean().unstack()
    monthly = legs[5] - legs[1]
    return 12 * monthly.mean(), monthly.mean() / (monthly.std(ddof=1) / np.sqrt(len(monthly)))


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
income = pd.read_parquet("quarterly_income.parquet")

signal = founder_signal(panel, founders, income)
frame = panel.merge(signal, on=["date", "company_id"], how="left")
state = founder_state(panel, founders)
family = state[state["founder_stake"] > 0]
scored_family = family.merge(signal, on=["date", "company_id"], how="left")
latest = latest_income(income, sorted(panel["date"].unique()))
family_income = family.merge(latest, on=["date", "company_id"], how="left")

ic = ic_series(frame, "score")
from signals import founder_score  # noqa: E402

plain = state.merge(founder_score(state), on=["date", "company_id"], how="left")
spread = quintile_spread(frame, "score")
FINDINGS = {
    "excluded_share": float(1 - (family_income["net_income_m"] > 0).mean()),
    "ic_mean": float(ic.mean()),
    "ic_nw_t": float(newey_west_t(ic)),
    "spread": float(spread[0]),
    "spread_t": float(spread[1]),
    "plain_ic": float(ic_series(plain, "score").mean()),
    "clears_plan_hurdle": bool(newey_west_t(ic) > 2.64),
    "explanation": "Leaving out family companies that are not profitable raises the IC, but the result still does not "
                   "clear the hurdle the plan set, it is a variation chosen after the plain score was seen, and a profit "
                   "filter is a quality tilt that C8.4 must test.",
}

report = f"""# Founders, profitable ones only

## Findings
Among profitable family companies (the {FINDINGS['excluded_share']:.1%} of family company-months whose latest known
quarter showed no profit are left out), the founder score's mean monthly IC is {FINDINGS['ic_mean']:.4f} with a
Newey-West t of {FINDINGS['ic_nw_t']:.2f}, against {FINDINGS['plain_ic']:.4f} for the plain score. Its quintile spread is
{FINDINGS['spread']:.4f} a year (t = {FINDINGS['spread_t']:.2f}). It does not clear the plan's hurdle of 2.64.

## Limitations
The profit filter is a variation added after the plain score was seen, so the hurdle should count it. It is also a
quality tilt: loss-makers include the companies about to fail. Sixty-five months of one simulated market, gross of
costs; nothing here is a forecast.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
