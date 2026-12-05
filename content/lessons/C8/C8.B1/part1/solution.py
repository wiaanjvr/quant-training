import pandas as pd


def _state(facts, panel_date, date_column):
    known = facts.loc[facts[date_column] <= panel_date]
    return (
        known.sort_values(["effective_on", "published_on"], kind="stable")
        .drop_duplicates("company_id", keep="last")
        .set_index("company_id")["founder_stake"]
    )


def point_in_time_score(panel, facts):
    """Monthly family-stake score using only information published by each formation date."""
    rows = []
    ordered = panel.sort_values(["date", "company_id"], kind="stable")
    for date, block in ordered.groupby("date", sort=True):
        state = _state(facts, date, "published_on")
        joined = block.merge(
            state.rename("founder_stake").reset_index(),
            on="company_id",
            how="left",
        )
        family = joined.loc[joined["founder_stake"].fillna(0.0) > 0].copy()
        if not len(family):
            continue
        low, high = family["founder_stake"].quantile([0.01, 0.99])
        family["raw"] = family["founder_stake"].clip(low, high)
        raw = family.groupby("sector", sort=False)["raw"]
        enough = raw.transform("size") >= 5
        family["score"] = ((family["raw"] - raw.transform("mean")) / raw.transform("std")).where(enough)
        rows.append(family[["date", "company_id", "score"]])
    return pd.concat(rows, ignore_index=True).sort_values(
        ["date", "company_id"], kind="stable"
    ).reset_index(drop=True)


def audit_evidence(panel, facts, vendor_universe):
    """Count survivor deletion and effective-date leakage independently of the score."""
    vendor_ids = set(vendor_universe["company_id"].astype(int))
    published, effective = [], []
    for date in sorted(panel["date"].unique()):
        block = panel.loc[panel["date"] == date]
        published_state = _state(facts, date, "published_on").reindex(block["company_id"]).to_numpy()
        effective_state = _state(facts, date, "effective_on").reindex(block["company_id"]).to_numpy()
        published.append(pd.Series(published_state, index=block.index))
        effective.append(pd.Series(effective_state, index=block.index))
    point_in_time = pd.concat(published).sort_index()
    as_effective = pd.concat(effective).sort_index()
    different = point_in_time.fillna(0.0).ne(as_effective.fillna(0.0))
    marked = panel.groupby("company_id")["survivor"].last().reindex(vendor_ids)
    return {
        "active_company_months": int(len(panel)),
        "missing_delisted_company_months": int((~panel["company_id"].isin(vendor_ids)).sum()),
        "premature_fact_company_months": int(different.sum()),
        "score_rows": int(len(point_in_time_score(panel, facts))),
        "universe_survivors_only": bool(
            len(marked) > 0 and marked.notna().all() and marked.all()
        ),
    }


panel = pd.read_csv("audit_panel.csv", parse_dates=["date", "return_date"])
facts = pd.read_csv("founder_facts.csv", parse_dates=["effective_on", "published_on"])
vendor = pd.read_csv("vendor_universe.csv")
audit = audit_evidence(panel, facts, vendor)
FINDINGS = {
    **audit,
    "audit_note": (
        "The vendor universe is selected at the end of the sample and removes companies that the firm could "
        "have held before they delisted. Effective-date founder states also use facts before their publication "
        "dates. The rebuilt score therefore uses the live universe and published state, but it still describes "
        "one simulated market and cannot establish a founder premium by itself."
    ),
}
score = point_in_time_score(panel, facts)
print(audit)
print(score.head().to_string(index=False))

