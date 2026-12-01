import csv
import json


def convert_fee_schedule(csv_path, json_path):
    """Convert the fee schedule CSV to a JSON list of tiers. Returns the number of tiers written."""
    tiers = []
    with open(csv_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            tiers.append(
                {
                    "tier": row["tier"].strip(),
                    "min_assets": float(row["min_assets"].replace(",", "")),
                    "annual_rate": float(row["annual_fee_bp"]) / 10_000,  # basis points to a decimal
                }
            )
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(tiers, handle, indent=2)
    return len(tiers)


def rate_for(json_path, tier):
    """Annual fee rate, as a decimal, of the named tier in the JSON file. Raises ValueError if it is absent."""
    with open(json_path, encoding="utf-8") as handle:
        tiers = json.load(handle)
    for entry in tiers:
        if entry["tier"] == tier:
            return entry["annual_rate"]
    raise ValueError(f"unknown fee tier: '{tier}'")
