import pandas as pd


def fill_fixings(fixings, limit=2):
    """(filled, filled_days): a rate for every business day, gaps carried forward for at most `limit` days."""
    ...


fixings = pd.read_csv("zar_fixings_2026q3.csv", parse_dates=["date"]).set_index("date")["usd_per_unit"]
print(len(fixings), "rows;", int(fixings.isna().sum()), "empty")
