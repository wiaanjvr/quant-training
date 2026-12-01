from pathlib import Path

import pandas as pd

STATEMENT = "custodian_positions_2026-10-31.csv"


def load_positions(path):
    """Return (positions, control_total): the statement cleaned, and the TOTAL line's quantity as an int."""
    raw = pd.read_csv(path, skiprows=2, thousands=",")
    # Split off the TOTAL row, rename the columns by name, clean tickers and dates, drop duplicates,
    # and reset the index.
    return raw, 0


def firm_closes(prices, date):
    """The firm's closing prices on `date` as a Series indexed by ticker."""
    return pd.Series(dtype=float)


def fill_prices(positions, closes):
    """A new table with missing prices taken from `closes`, market values recomputed, and price_source."""
    return positions


def check_positions(positions, control_total):
    """The statement's data contract: one assert with a message per rule."""
    # assert <condition>, "<what is wrong>"


# Try your functions here. Run executes this file; Submit assesses the functions.
lines = Path(STATEMENT).read_text(encoding="utf-8").splitlines()
print("\n".join(lines[:6]))
print("...")
print("\n".join(lines[-2:]))
