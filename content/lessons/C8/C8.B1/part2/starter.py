import pandas as pd

# Reviewed C8.B1 Part 1 implementation.
def _state(facts, panel_date, date_column):
    known = facts.loc[facts[date_column] <= panel_date]
    return known.sort_values(["effective_on", "published_on"], kind="stable").drop_duplicates(
        "company_id", keep="last"
    ).set_index("company_id")["founder_stake"]


def point_in_time_score(panel, facts):
    rows = []
    for date, block in panel.sort_values(["date", "company_id"]).groupby("date"):
        state = _state(facts, date, "published_on")
        joined = block.merge(state.rename("founder_stake").reset_index(), on="company_id", how="left")
        family = joined.loc[joined["founder_stake"].fillna(0.0) > 0].copy()
        low, high = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(low, high)
        by = family.groupby("sector")["raw"]
        family["score"] = ((family["raw"] - by.transform("mean")) / by.transform("std")).where(
            by.transform("size") >= 5
        )
        rows.append(family[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(["date", "company_id"]).reset_index(drop=True)


# Implement target_weights and costed_backtest. Build FINDINGS from the returned audit.

