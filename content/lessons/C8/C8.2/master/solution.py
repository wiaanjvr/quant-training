"""An audit of a research dataset against the firm's point-in-time data."""
import numpy as np
import pandas as pd

from pit import founder_state

KEY = ["date", "company_id"]


def audit(dataset, panel, founders):
    """Counts of rows missing, extra, with founder facts not yet published, or with wrong returns."""
    state = founder_state(panel[KEY + ["next_return"]], founders)
    both = state.merge(dataset[KEY + ["founder_ceo", "founder_stake", "next_return"]], on=KEY, how="outer",
                       suffixes=("_pit", "_data"), indicator=True)
    shared = both[both["_merge"] == "both"]

    def differs(column):
        a, b = shared[f"{column}_pit"].to_numpy(float), shared[f"{column}_data"].to_numpy(float)
        return ~((a == b) | (np.isnan(a) & np.isnan(b)))

    wrong_founder = differs("founder_ceo") | differs("founder_stake")
    wrong_return = ~(np.abs(shared["next_return_pit"].to_numpy(float) - shared["next_return_data"].to_numpy(float)) <= 1e-9)
    return {
        "missing_rows": int((both["_merge"] == "left_only").sum()),
        "missing_companies": int(len(set(panel["company_id"]) - set(dataset["company_id"]))),
        "extra_rows": int((both["_merge"] == "right_only").sum()),
        "wrong_founder_rows": int(wrong_founder.sum()),
        "wrong_returns": int(wrong_return.sum()),
    }


def founder_led_spread(frame):
    legs = frame[frame["founder_ceo"].notna()].groupby(["date", "founder_ceo"])["next_return"].mean().unstack()
    monthly = (legs[1] - legs[0]).dropna()
    return 12 * monthly.mean(), monthly.mean() / (monthly.std(ddof=1) / np.sqrt(len(monthly)))


dataset = pd.read_parquet("dev_dataset.parquet")
panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])

counts = audit(dataset, panel, founders)
dev = founder_led_spread(dataset)
repaired = founder_led_spread(founder_state(panel, founders))
FINDINGS = {**counts,
            "dev_spread": float(dev[0]), "dev_spread_t": float(dev[1]),
            "repaired_spread": float(repaired[0]), "repaired_spread_t": float(repaired[1]),
            "usable": False,
            "explanation": "The dataset is complete-looking but starts from today's companies and dates each founder fact "
                           "by when it became true, so it leaves out every company that delisted and uses facts before "
                           "they were published. Rebuilt point in time, the screen's spread changes sign, though neither "
                           "version is reliably different from zero."}

report = f"""# Audit of the founder-led screen's dataset

## Findings
Dev's dataset misses {counts['missing_rows']:,} company-months from {counts['missing_companies']} companies that later
delisted, and {counts['wrong_founder_rows']:,} rows hold founder facts the firm had not yet seen. On it, founder-led
companies beat the rest by {FINDINGS['dev_spread']:.4f} a year (t = {FINDINGS['dev_spread_t']:.2f}); repaired, the spread
is {FINDINGS['repaired_spread']:.4f} a year (t = {FINDINGS['repaired_spread_t']:.2f}). Neither is reliably different from zero.

## Limitations
The audit compares against the firm's own point-in-time data and finds only the kinds of error it looks for. Both
spreads come from 65 months of one simulated market, with wide uncertainty, and say nothing about future returns or
about founders in real markets.
"""
with open("report.md", "w", encoding="utf-8") as handle:
    handle.write(report)
print(report)
