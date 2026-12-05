"""The vendor's submitted strategy-selection script (intentionally flawed)."""
import json

import pandas as pd


def selected_variation():
    with open("vendor_claim.json", encoding="utf-8") as handle:
        claim = json.load(handle)
    returns = pd.read_csv("vendor_variations.csv", parse_dates=["return_date"])
    window = returns.iloc[:24]
    sharpes = window.drop(columns="return_date").mean() / window.drop(columns="return_date").std(ddof=1)
    winner = sharpes.idxmax()
    assert winner == claim["chosen_variation"]
    return winner


def vendor_targets(panel):
    # Flaws by design: today's survivors are back-filled, unpublished effective states are used,
    # the outcome is used in the score, and the top fifth earns the same date's return.
    survivors = pd.read_csv("vendor_universe.csv")
    rows = panel.merge(survivors[["company_id"]], on="company_id", how="inner").copy()
    rank = rows.groupby("date")["next_return"].rank(method="first", pct=True)
    top = rows.loc[rank > 0.8, ["date", "company_id"]]
    return top.assign(weight=1 / top.groupby("date")["company_id"].transform("count"))
