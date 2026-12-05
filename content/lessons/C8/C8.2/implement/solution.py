"""Founder facts joined to the research panel as the firm knew them."""
import pandas as pd


def founder_state(panel, founders, dated_by="published_on"):
    """A copy of `panel` (same index and order) with founder_ceo and founder_stake in force on each row's date.

    Point in time (`dated_by="published_on"`): the latest effective row among those published by the date.
    Year-end dating (`dated_by="effective_on"`): the latest row that had become true by the date, published or not.
    """
    left = panel.reset_index(drop=True).assign(__pos__=range(len(panel))).sort_values("date", kind="stable")
    right = founders[["company_id", "effective_on", "founder_ceo", "founder_stake"]].assign(__key__=founders[dated_by])
    right = right.sort_values(["__key__", "effective_on"], kind="stable")[["company_id", "__key__", "founder_ceo", "founder_stake"]]
    joined = pd.merge_asof(left, right, left_on="date", right_on="__key__", by="company_id", direction="backward")
    joined = joined.sort_values("__pos__").drop(columns=["__pos__", "__key__"])
    joined.index = panel.index
    return joined


panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
clean = founder_state(panel, founders)
dated = founder_state(panel, founders, dated_by="effective_on")

day = clean[clean["date"] == "2024-06-28"]
print(f"28 June 2024: {day['founder_ceo'].mean():.1%} founder-led, {(day['founder_stake'] > 0).sum()} family companies")
differ = (clean[["founder_ceo", "founder_stake"]].fillna(-1) != dated[["founder_ceo", "founder_stake"]].fillna(-1)).any(axis=1)
print(f"Company-months where the datings disagree: {differ.sum():,} of {len(panel):,}")
