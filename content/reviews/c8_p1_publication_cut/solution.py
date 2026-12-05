import pandas as pd


def stake_in_force(founders, as_of):
    """Return the latest effective founder stakes published by as_of."""
    known = founders.loc[
        pd.to_datetime(founders["published_on"]) <= pd.to_datetime(as_of)
    ].copy()
    latest = (
        known.sort_values(["effective_on", "published_on"])
        .groupby("company_id", sort=False)
        .tail(1)
    )
    return (
        latest.set_index("company_id")["founder_stake"]
        .sort_index()
        .rename("founder_stake")
    )
