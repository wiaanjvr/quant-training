import csv
import json
from pathlib import Path


def latest_export(folder):
    """Return the Path of the most recent positions_YYYY-MM-DD.csv in folder. Raises FileNotFoundError if there is none."""
    matches = sorted(Path(folder).glob("positions_*.csv"))
    if not matches:
        raise FileNotFoundError(f"no positions export in {folder}")
    return matches[-1]


def read_positions(path):
    """Return the export's rows as a list of dicts: account, ticker, quantity (int), price (float), currency."""
    positions = []
    with open(path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            positions.append(
                {
                    "account": row["account"].strip(),
                    "ticker": row["ticker"].strip().upper(),
                    "quantity": int(row["quantity"]),
                    "price": float(row["price"]),
                    "currency": row["currency"].strip().upper(),
                }
            )
    return positions


def value_by_currency(positions):
    """Return a dict of currency -> total market value (quantity x price) held in that currency."""
    totals = {}
    for position in positions:
        currency = position["currency"]
        totals[currency] = totals.get(currency, 0.0) + position["quantity"] * position["price"]
    return totals


def write_summary(summary, path):
    """Write the summary dict to path as indented JSON."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)


# Try your functions here. Run executes this file; Submit assesses the functions.
export = latest_export("exports")
positions = read_positions(export)
summary = value_by_currency(positions)
write_summary(summary, "summary.json")
print(export.name, "->", len(positions), "positions")
print(Path("summary.json").read_text(encoding="utf-8"))
