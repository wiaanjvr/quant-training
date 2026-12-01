import pandas as pd


def fill_fixings(fixings, limit=2):
    """(filled, filled_days): a rate for every business day, gaps carried forward for at most `limit` days."""
    calendar = fixings.reindex(pd.bdate_range(fixings.index.min(), fixings.index.max()))
    filled = calendar.ffill(limit=limit)
    was_filled = calendar.isna() & filled.notna()
    return filled, list(filled.index[was_filled])


fixings = pd.read_csv("zar_fixings_2026q3.csv", parse_dates=["date"]).set_index("date")["usd_per_unit"]
filled, filled_days = fill_fixings(fixings)
print(len(filled), "business days;", len(filled_days), "filled;", int(filled.isna().sum()), "left for Camille")
print([str(day.date()) for day in filled_days])
