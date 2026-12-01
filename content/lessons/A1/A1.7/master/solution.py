import csv
import json
from pathlib import Path

# Constants: named once in capitals, never reassigned, read by the functions below.
FIELDS = ["account", "ticker", "quantity", "price", "currency"]
CURRENCIES = {"USD", "GBP", "EUR", "ZAR"}


def csv_rows(path):
    """Return the rows of a Lockhart CSV export as dicts of text. Raises ValueError if a column is missing."""
    with open(path, encoding="utf-8-sig", newline="") as handle:  # utf-8-sig drops the byte-order mark
        reader = csv.DictReader(handle)
        header = reader.fieldnames
        if header is None:  # a file with nothing in it has no header at all
            header = []
        missing = [name for name in FIELDS if name not in header]
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(missing)}")
        return list(reader)


def json_rows(path):
    """Return the positions of a Tidewater JSON export. Raises ValueError if there is no "positions" key."""
    with open(path, encoding="utf-8") as handle:
        document = json.load(handle)
    if "positions" not in document:
        raise ValueError(f'{path.name} has no "positions" key')
    return document["positions"]


def clean_position(raw, source):
    """Return a clean position from one raw row, whose values may be text or numbers.

    Raises ValueError, naming the field at fault, if the position is not usable.
    """
    quantity_value = raw["quantity"]
    try:
        quantity = float(quantity_value)
    except ValueError as error:
        raise ValueError(f"quantity is not a number: '{quantity_value}'") from error
    if quantity != int(quantity) or quantity < 1:
        raise ValueError(f"quantity must be a whole number of at least 1, got {quantity_value}")

    price_value = raw["price"]
    try:
        price = float(price_value)
    except ValueError as error:
        raise ValueError(f"price is not a number: '{price_value}'") from error
    if price <= 0:
        raise ValueError(f"price must be above zero, got {price}")

    currency = raw["currency"].strip().upper()
    if currency not in CURRENCIES:
        raise ValueError(f"currency is not one the firm holds: '{currency}'")

    return {
        "source": source,
        "account": raw["account"].strip(),
        "ticker": raw["ticker"].strip().upper(),
        "quantity": int(quantity),
        "price": price,
        "currency": currency,
    }


def consolidate(folder, output):
    """Combine every .csv and .json export in folder into one JSON book at output.

    Returns {"files": names read, "accepted": positions written, "rejected": [(file name, row, reason)]}.
    Raises FileNotFoundError if the folder holds no export, and ValueError if a file's structure is wrong;
    in either case output is not written.
    """
    paths = [path for path in sorted(Path(folder).glob("*")) if path.suffix in {".csv", ".json"}]
    if not paths:
        raise FileNotFoundError(f"no .csv or .json export in {folder}")

    accepted = []
    rejected = []
    for path in paths:
        if path.suffix == ".csv":
            rows = csv_rows(path)
        else:
            rows = json_rows(path)
        for row_number, raw in enumerate(rows, start=1):
            try:
                accepted.append(clean_position(raw, path.name))
            except ValueError as error:
                rejected.append((path.name, row_number, str(error)))

    # Every file has been read without a refusal: only now is the book written.
    with open(output, "w", encoding="utf-8") as handle:
        json.dump(accepted, handle, indent=2)

    return {"files": [path.name for path in paths], "accepted": len(accepted), "rejected": rejected}
