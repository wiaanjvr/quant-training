"""Tobias's first founder test, taken apart one trap at a time."""
import pandas as pd

from pit import founder_state


def stake_ic(frame):
    """Monthly Spearman correlation between the family stake and next month's return, among family companies."""
    family = frame[(frame["founder_stake"] > 0) & frame["next_return"].notna()]
    out = {}
    for date, group in family.groupby("date"):
        if len(group) >= 2:
            out[date] = group["founder_stake"].corr(group["next_return"], method="spearman")
    return pd.Series(out, dtype=float).sort_index()


def summary(ic):
    return float(ic.mean()), float(ic.mean() / (ic.std(ddof=1) / len(ic) ** 0.5))


def vendor_frame(prices, founders):
    """Tobias's test as he ran it: the vendor's month ends, next month's local-currency return, founders by effective_on."""
    month_end = prices.groupby(prices["date"].dt.to_period("M"))["date"].transform("max")
    vp = prices[prices["date"] == month_end].sort_values(["ticker", "date"]).copy()
    vp["next_return"] = vp.groupby("ticker")["close"].shift(-1) / vp["close"] - 1
    vp = vp[(vp["date"] >= "2021-05-31") & (vp["date"] <= "2026-09-30")]
    rows = founders.sort_values(["effective_on", "published_on"])[["ticker", "effective_on", "founder_stake"]]
    return pd.merge_asof(vp.sort_values("date"), rows, left_on="date", right_on="effective_on", by="ticker")


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
vendor = summary(stake_ic(vendor_frame(pd.read_csv("vendor_prices.csv", parse_dates=["date"]), founders)))
results = {}
for dating in ("effective_on", "published_on"):
    joined = founder_state(panel, founders, dated_by=dating)
    results[(dating, "survivors")] = summary(stake_ic(joined[joined["survivor"]]))
    results[(dating, "all")] = summary(stake_ic(joined))

trap, surv = results[("effective_on", "survivors")], results[("published_on", "survivors")]
look, clean = results[("effective_on", "all")], results[("published_on", "all")]
FINDINGS = {
    "ic_vendor": vendor[0], "ic_vendor_t": vendor[1],
    "ic_trap": trap[0], "ic_trap_t": trap[1],
    "ic_survivors": surv[0], "ic_survivors_t": surv[1],
    "ic_look_ahead": look[0], "ic_look_ahead_t": look[1],
    "ic_clean": clean[0], "ic_clean_t": clean[1],
    "survivorship_effect": surv[0] - clean[0],
    "look_ahead_effect": look[0] - clean[0],
    "missing_companies": int(panel.loc[~panel["survivor"], "company_id"].nunique()),
    "clears_plan_hurdle": bool(clean[1] > 2.64),
    "explanation": "Most of Tobias's result came from the data, not the founders. Dropping the companies that later "
                   "delisted and using each stake before it was published both raised the IC; point in time on every "
                   "company, the IC is small and does not clear the hurdle the plan set in advance.",
}

report = f"""# The founder test, rebuilt

## Findings
Tobias's test on the vendor's file gives a mean monthly IC of {FINDINGS['ic_vendor']:.4f} with
t = {FINDINGS['ic_vendor_t']:.2f}; on the firm's panel, survivors only with founder data dated by when it became true, it
gives {FINDINGS['ic_trap']:.4f} (t = {FINDINGS['ic_trap_t']:.2f}). Point in time, on every company including the
{FINDINGS['missing_companies']} that later delisted, the IC is {FINDINGS['ic_clean']:.4f} with t = {FINDINGS['ic_clean_t']:.2f}.
Survivorship alone adds {FINDINGS['survivorship_effect']:.4f} and year-end dating alone {FINDINGS['look_ahead_effect']:.4f}.
The clean result does not clear the plan's hurdle of 2.64.

## Limitations
The clean figure is still an estimate from 65 months of one simulated market, and its standard error is large. Clean
data removes the biases we know about; it cannot prove the publication dates are right. Nothing here says anything
about future returns or about founders in real markets.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
