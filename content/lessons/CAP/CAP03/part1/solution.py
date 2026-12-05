"""A preregistered, point-in-time research dataset for the founder-ownership study."""
from pathlib import Path

import pandas as pd


PROTOCOL = {
    "hypothesis": "The sector-standardised founder-ownership score predicts the next month's cross-sectional USD return.",
    "null": "The signal's mean information coefficient is zero.",
    "alpha": 0.05,
    "sided": "two-sided",
    "primary_signal": "sector_score",
    "variations": ["sector_score", "winsorised_stake", "sector_rank"],
    "universe": (
        "Every company with a point-in-time market capitalisation at each month end from "
        "2021-05-31 to 2026-09-30, including companies that later delisted."
    ),
    "formation_start": "2021-05-31",
    "formation_end": "2026-09-30",
    "development_months": 53,
    "holdout_months": 12,
    "train_months": 24,
    "test_months": 6,
    "aum_usd_m": 25,
    "seed": 20261205,
    "decision_rule": (
        "Test the three named encodings at 0.05, adjust their spanning p-values by Holm's procedure, "
        "and claim novelty only if the preregistered hurdle is met."
    ),
    "exploratory_rule": (
        "Any signal, universe, filter, cost or selection rule not named here is exploratory and needs "
        "new data for confirmatory evidence."
    ),
}


def pre_register(path="protocol.md"):
    """Write the locked research protocol and return it as structured data."""
    variants = ", ".join(PROTOCOL["variations"])
    text = f"""# CAP03 research protocol

## Hypothesis
{PROTOCOL["hypothesis"]} The null is that the mean information coefficient is zero. The primary test is
`{PROTOCOL["primary_signal"]}`, uses two-sided inference at {PROTOCOL["alpha"]:.2f}, and is recorded before
performance data are examined.

## Data and universe
{PROTOCOL["universe"]} Signals use only founder rows published by the formation date. A company's next-month
return is an outcome label and is never a feature. Commission, half spread and square-root market impact are
charged at USD {PROTOCOL["aum_usd_m"]} million.

## Method
Signals are evaluated as monthly information coefficients and as 2-by-3 factors spanned by MKT_RF, SMB, HML,
QUAL and MOM. Rolling {PROTOCOL["train_months"]}-month training blocks select among the three encodings and
earn the next {PROTOCOL["test_months"]} months. All code uses seed {PROTOCOL["seed"]} for permutations.

## Multiple testing
The declared family contains exactly three variations: {variants}. Their factor-spanning p-values receive
Holm adjustment. Any other version is exploratory and needs new data before it can be treated as evidence.

## Locked holdout
The first {PROTOCOL["development_months"]} formation months are development data. The final
{PROTOCOL["holdout_months"]} months are a single holdout. The protocol fixes the selection rule, cost model,
windows, AUM and seed before that holdout is opened.
"""
    Path(path).write_text(text, encoding="utf-8")
    return dict(PROTOCOL)


def build_dataset(panel, founders):
    """Attach the founder state published by each point-in-time formation date."""
    base = panel.copy()
    raw = founders.copy()
    for column in ("effective_on", "published_on"):
        raw[column] = pd.to_datetime(raw[column])
    raw = raw.sort_values(["company_id", "effective_on", "published_on"], kind="stable")
    states = []
    for date in pd.DatetimeIndex(pd.Series(base["date"]).unique()).sort_values():
        known = raw[raw["published_on"] <= date]
        latest = known.groupby("company_id", sort=False).tail(1)
        states.append(
            latest.assign(date=date)[
                ["date", "company_id", "founder_ceo", "founder_stake"]
            ]
        )
    state = pd.concat(states, ignore_index=True) if states else pd.DataFrame(
        columns=["date", "company_id", "founder_ceo", "founder_stake"]
    )
    base["date"] = pd.to_datetime(base["date"])
    output = base.merge(state, on=["date", "company_id"], how="left", sort=False)
    return output.sort_values(["date", "company_id"], kind="stable").reset_index(drop=True)


def audit_dataset(dataset):
    """Integer counts that make the universe and missing states visible."""
    return {
        "rows": int(len(dataset)),
        "months": int(dataset["date"].nunique()),
        "companies": int(dataset["company_id"].nunique()),
        "delisted_companies": int(dataset.loc[~dataset["survivor"], "company_id"].nunique()),
        "delisted_rows": int((~dataset["survivor"]).sum()),
        "unknown_founder_rows": int(dataset["founder_ceo"].isna().sum()),
        "duplicate_keys": int(dataset.duplicated(["date", "company_id"]).sum()),
    }


PROTOCOL = pre_register()
panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
DATASET = build_dataset(panel, founders)
AUDIT = audit_dataset(DATASET)
