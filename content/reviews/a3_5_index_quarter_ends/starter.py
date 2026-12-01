import pandas as pd


def quarterly_returns(levels):
    """Returns from one calendar quarter-end level to the next, labelled with quarter-ends; first quarter dropped."""
    ...


# The fourth quarter of 2026 is not over yet, so the letter uses levels up to the end of September.
index = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
levels = index.loc[:"2026-09-30"]
print(levels.tail())
