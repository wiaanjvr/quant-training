# Explore: how long listed companies survive. Nothing here is graded.
import sqlite3

import numpy as np
import pandas as pd

with sqlite3.connect("screening.db") as con:
    companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"])

start, end = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-10-30")     # the database's first and last days
delisted = companies["delisted_on"].notna().to_numpy()
# Age scale: years since listing, to delisting or (censored) to the last day
exit_age = ((companies["delisted_on"].fillna(end) - companies["listed_on"]).dt.days / 365.25).to_numpy()
# The age at which the database first sees each company
entry_age = ((companies["listed_on"].clip(lower=start) - companies["listed_on"]).dt.days / 365.25).to_numpy()


def kaplan_meier(durations, events, entry=None):
    """Survival just after each event time; a company is at risk at t if entry < t <= its duration."""
    entry = np.zeros_like(durations) if entry is None else entry
    survival, table = 1.0, {}
    for t in np.unique(durations[events]):
        at_risk = ((entry < t) & (durations >= t)).sum()
        survival *= 1 - ((durations == t) & events).sum() / at_risk
        table[t] = survival
    return pd.Series(table)


naive = kaplan_meier(exit_age, delisted)
print(f"{len(companies)} companies, {delisted.sum()} delisted; naive survival to age 25: {naive[naive.index <= 25].iloc[-1]:.3f}")
