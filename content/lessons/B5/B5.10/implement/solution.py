import sqlite3

import numpy as np
import pandas as pd


def kaplan_meier(durations, events, entry=None):
    """Kaplan-Meier survival with Greenwood standard errors; subjects are at risk when entry < t <= duration."""
    durations = np.asarray(durations, dtype=float)
    events = np.asarray(events).astype(bool)
    entry = np.zeros_like(durations) if entry is None else np.asarray(entry, dtype=float)
    survival, greenwood, rows = 1.0, 0.0, []
    for t in np.unique(durations[events]):
        at_risk = int(((entry < t) & (durations >= t)).sum())
        exits = int(((durations == t) & events).sum())
        survival *= 1 - exits / at_risk
        greenwood += exits / (at_risk * (at_risk - exits)) if at_risk > exits else np.inf
        rows.append((t, at_risk, exits, survival, survival * np.sqrt(greenwood)))
    return pd.DataFrame(rows, columns=["time", "at_risk", "events", "survival", "se"]).set_index("time")


with sqlite3.connect("screening.db") as con:
    companies = pd.read_sql("SELECT * FROM companies", con, parse_dates=["listed_on", "delisted_on"])

first_day, last_day = pd.Timestamp("2021-01-01"), pd.Timestamp("2026-10-30")
delisted = companies["delisted_on"].notna()
exit_age = (companies["delisted_on"].fillna(last_day) - companies["listed_on"]).dt.days / 365.25
entry_age = (companies["listed_on"].clip(lower=first_day) - companies["listed_on"]).dt.days / 365.25

naive = kaplan_meier(exit_age, delisted)
delayed = kaplan_meier(exit_age, delisted, entry_age)
for age in (10, 25, 50):
    before, after = naive[naive.index <= age].iloc[-1], delayed[delayed.index <= age].iloc[-1]
    print(f"to age {age}: {before['survival']:.3f} ignoring entry, {after['survival']:.3f} (se {after['se']:.3f}) with delayed entry")
