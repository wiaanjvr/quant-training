# The ingestion script, part 2: validate every row.
# Write clean_position and ingest to the specification, below the reference solution to part 1.

import csv
import json
import math

from vh.universe import load_universe

# ---- Reference solution to part 1 --------------------------------------------------

COLUMNS = ["account", "ticker", "quantity", "price", "currency", "market_value"]


def read_positions(path):
    """Read the custodian's position export: a list of raw rows, one dict per position.

    Each row holds its line number in the file under "line" and the six fields as text, exactly
    as they arrived. Raises ValueError if the file as a whole cannot be trusted.
    """
    lines = []
    with open(path, newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        for fields in reader:
            if fields:  # a completely empty line arrives as an empty list
                lines.append((reader.line_num, fields))

    if len(lines) < 2:
        raise ValueError("the export needs at least a header and a trailer")
    header = [name.strip().lower() for name in lines[0][1]]
    if header != COLUMNS:
        raise ValueError(f"unexpected header: {lines[0][1]}")

    trailer_line, trailer = lines[-1]
    if len(trailer) != 2 or trailer[0].strip() != "TRAILER":
        raise ValueError(f"line {trailer_line}: no trailer, so the export may be truncated")
    try:
        promised = int(trailer[1])
    except ValueError as error:
        raise ValueError(f"line {trailer_line}: the trailer count is not a whole number: '{trailer[1]}'") from error

    rows = []
    for line_number, fields in lines[1:-1]:
        if len(fields) != len(COLUMNS):
            raise ValueError(f"line {line_number}: expected {len(COLUMNS)} fields, found {len(fields)}")
        row = {"line": line_number}
        for name, value in zip(COLUMNS, fields):
            row[name] = value
        rows.append(row)
    if len(rows) != promised:
        raise ValueError(f"the trailer promises {promised} rows but the export holds {len(rows)}")
    return rows


def load_fx_rates(path):
    """Read the vendor's FX file: a dict of currency code -> US dollars per one unit, as floats."""
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    if "base" not in data or data["base"] != "USD":
        raise ValueError("the FX file must quote its rates against USD")
    if "rates" not in data:
        raise ValueError("the FX file has no rates")
    rates = {}
    for currency, value in data["rates"].items():
        try:
            rate = float(value)
        except (TypeError, ValueError) as error:
            raise ValueError(f"the FX rate for {currency} is not a number: {value}") from error
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError(f"the FX rate for {currency} must be a positive number, got {value}")
        rates[currency.strip().upper()] = rate
    return rates


def load_securities(path):
    """The firm's universe as a lookup: ticker -> listing currency."""
    return {record["ticker"]: record["currency"] for record in load_universe(path)}


# ---- Part 2: your work starts here -------------------------------------------------


if __name__ == "__main__":
    rows = read_positions("positions.csv")
    securities = load_securities("universe.csv")
    fx_rates = load_fx_rates("fx_rates.json")
    print(len(rows), "rows read,", len(securities), "securities,", len(fx_rates), "FX rates")
