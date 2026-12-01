import pandas as pd


def quarterly_returns(levels):
    """Returns from one calendar quarter-end level to the next, labelled with quarter-ends; first quarter dropped."""
    quarter_end = levels.resample("QE").last()
    return quarter_end.pct_change(fill_method=None).iloc[1:]


# The fourth quarter of 2026 is not over yet, so the letter uses levels up to the end of September.
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
levels = index.loc[:"2026-09-30"]
print(quarterly_returns(levels).round(4))
