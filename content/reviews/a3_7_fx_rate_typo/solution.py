import numpy as np
import pandas as pd


def suspect_dates(rates, threshold=10.0):
    """Dates whose change from the previous day lies more than `threshold` robust standard deviations from the median."""
    changes = rates / rates.shift(1) - 1
    centre = changes.median()
    spread = 1.4826 * (changes - centre).abs().median()
    scores = (changes - centre) / spread
    return list(scores.index[scores.abs() > threshold])


fx = pd.read_csv("fx_rates.csv", parse_dates=["date"])
zar = fx[fx["currency"] == "ZAR"].set_index("date")["usd_per_unit"]
as_used = zar.copy()
as_used.loc["2026-10-08"] = 0.5955          # the rate the statement run picked up
print(suspect_dates(as_used))
