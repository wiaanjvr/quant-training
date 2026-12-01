from pathlib import Path

import pandas as pd


def read_london(path):
    """London closes in pounds, indexed by date. Raises ValueError for an export of another SEDOL."""
    ...


def statement_table(london, johannesburg, zar_per_gbp, london_shares, johannesburg_shares):
    """One row per Johannesburg date: London close in force, whether London traded, Johannesburg close,
    rate and value in rand."""
    ...


def save_table(table, path):
    """Write the table to path as Parquet, creating missing folders."""
    ...


# Try your functions here. Run executes this file; Submit assesses the functions.
print(Path("exports/lse_amberley_2026-06.csv").read_text(encoding="utf-8")[:200])
