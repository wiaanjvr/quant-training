import csv
import json
from pathlib import Path


def latest_export(folder):
    """Return the Path of the most recent positions_YYYY-MM-DD.csv in folder. Raises FileNotFoundError if there is none."""
    # Sort the paths that match the pattern and return the last one.
    return None


def read_positions(path):
    """Return the export's rows as a list of dicts: account, ticker, quantity (int), price (float), currency."""
    positions = []
    # Open the file with `with`, read it with csv.DictReader, and append one clean dict per row.
    return positions


def value_by_currency(positions):
    """Return a dict of currency -> total market value (quantity x price) held in that currency."""
    totals = {}
    return totals


def write_summary(summary, path):
    """Write the summary dict to path as indented JSON."""
    # Open the path for writing and hand the dict to json.dump.
    return None


# Try your functions here. Run executes this file; Submit assesses the functions.
print(sorted(Path("exports").glob("*")))
print(read_positions("exports/positions_2026-01-12.csv"))
