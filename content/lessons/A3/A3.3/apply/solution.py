from pathlib import Path

import pandas as pd

AMBERLEY_LONDON = "0841273"


def read_london(path):
    """London closes in pounds, indexed by date. Raises ValueError for an export of another SEDOL."""
    export = pd.read_csv(
        path, dtype={"SEDOL": str}, parse_dates=["Trade Date"], dayfirst=True, thousands=","
    )
    wrong = export.loc[export["SEDOL"] != AMBERLEY_LONDON, "SEDOL"]
    if len(wrong) > 0:
        raise ValueError(f"expected SEDOL {AMBERLEY_LONDON} on every row, found {sorted(set(wrong))}")
    closes = export.set_index("Trade Date")["Close (GBp)"] / 100
    closes.index.name = "date"
    return closes


def statement_table(london, johannesburg, zar_per_gbp, london_shares, johannesburg_shares):
    """One row per Johannesburg date: London close in force, whether London traded, Johannesburg close,
    rate and value in rand."""
    dates = johannesburg.index
    london_in_force = london.reindex(dates, method="ffill")
    rates = zar_per_gbp.loc[dates]
    table = pd.DataFrame(
        {
            "london_close": london_in_force,
            "london_traded": dates.isin(london.index),
            "johannesburg_close": johannesburg,
            "zar_per_gbp": rates,
        },
        index=dates,
    )
    table["value_zar"] = (
        table["london_close"] * london_shares * table["zar_per_gbp"] + table["johannesburg_close"] * johannesburg_shares
    )
    return table


def save_table(table, path):
    """Write the table to path as Parquet, creating missing folders."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path)


# Try your functions here. Run executes this file; Submit assesses the functions.
london = read_london("exports/lse_amberley_2026-06.csv")
johannesburg = pd.read_csv("prices/amberley_johannesburg.csv", parse_dates=["date"], index_col="date")["close"]
zar_per_gbp = pd.read_csv("prices/zar_per_gbp.csv", parse_dates=["date"], index_col="date")["zar_per_gbp"]

table = statement_table(london, johannesburg, zar_per_gbp, 24_000, 60_000)
print(table.loc[~table["london_traded"]])
save_table(table, "reports/amberley_statements_2026-06_09.parquet")
print(pd.read_parquet("reports/amberley_statements_2026-06_09.parquet").dtypes)
