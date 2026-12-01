from pathlib import Path

import pandas as pd

TOLERANCE = 0.01  # rand: one cent


def read_dated_csv(path, column):
    """`column` of a CSV file with an ISO `date` column, as a Series indexed by date."""
    return pd.read_csv(path, parse_dates=["date"], index_col="date")[column]


def read_london(path):
    """London closes from the firm's Parquet file, indexed by real dates (date32 arrives as object)."""
    frame = pd.read_parquet(path)
    frame["date"] = pd.to_datetime(frame["date"])
    return frame.set_index("date")["close"]


def audit(folder, london_shares, johannesburg_shares):
    """Every sent statement that differs from the correct value by a cent or more.

    Returns a DataFrame indexed by statement date with the columns sent, correct and difference (rand).
    """
    folder = Path(folder)
    london = read_london(folder / "amberley_london.parquet")
    johannesburg = read_dated_csv(folder / "amberley_johannesburg.csv", "close")
    rates = read_dated_csv(folder / "zar_per_gbp.csv", "zar_per_gbp")
    sent = pd.read_csv(
        folder / "sent_statements.csv", parse_dates=["statement_date"], index_col="statement_date"
    )["value_zar"]

    dates = sent.index
    correct = (
        london.reindex(dates, method="ffill") * london_shares * rates.loc[dates]
        + johannesburg.reindex(dates, method="ffill") * johannesburg_shares
    )
    table = pd.DataFrame({"sent": sent, "correct": correct, "difference": sent - correct}, index=dates)
    return table.loc[table["difference"].abs() >= TOLERANCE]


# Scratch area.
wrong = audit("delivery", 24_000, 60_000)
print(len(wrong), "wrong statements")
print(wrong.head())
