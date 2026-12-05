import pandas as pd


def published_state(panel, facts):
    rows = []
    for date, block in panel.sort_values(["date", "company_id"]).groupby("date"):
        known = (
            facts.loc[facts["published_on"] <= date]
            .sort_values(["effective_on", "published_on"])
            .drop_duplicates("company_id", keep="last")
            .set_index("company_id")["founder_stake"]
        )
        rows.append(
            block[["date", "company_id"]]
            .assign(founder_stake=block["company_id"].map(known))
            .sort_values("company_id")
        )
    return pd.concat(rows, ignore_index=True)[["date", "company_id", "founder_stake"]]


panel = pd.DataFrame(
    {
        "date": pd.to_datetime(["2025-03-31"] * 2 + ["2025-04-30"] * 2),
        "company_id": [1, 2, 1, 2],
    }
)
facts = pd.DataFrame(
    {
        "company_id": [1, 1, 2, 2],
        "effective_on": pd.to_datetime(["2023-12-31", "2024-12-31", "2023-12-31", "2024-12-31"]),
        "published_on": pd.to_datetime(["2024-04-02", "2025-04-03", "2024-04-02", "2025-03-20"]),
        "founder_stake": [0.2, 0.25, 0.1, 0.15],
    }
)
print(published_state(panel, facts))

