import csv

# Constants: named once in capitals, never reassigned, read by the functions below.
FIELDS = ["account", "ticker", "quantity", "price", "currency"]
CURRENCIES = {"USD", "GBP", "EUR", "ZAR"}


def clean_row(row):
    """Return a clean position from one DictReader row. Raises ValueError, naming the field, if a rule is broken."""
    ticker = row["ticker"].strip().upper()
    if ticker == "":
        raise ValueError("ticker is empty")

    quantity_text = row["quantity"]
    try:
        quantity = int(quantity_text.replace(",", ""))
    except ValueError as error:
        raise ValueError(f"quantity is not a whole number: '{quantity_text}'") from error
    if quantity <= 0:
        raise ValueError(f"quantity must be above zero, got {quantity}")

    price_text = row["price"]
    try:
        price = float(price_text.replace(",", ""))
    except ValueError as error:
        raise ValueError(f"price is not a number: '{price_text}'") from error
    if price <= 0:
        raise ValueError(f"price must be above zero, got {price}")

    currency = row["currency"].strip().upper()
    if currency not in CURRENCIES:
        raise ValueError(f"currency is not one the firm holds: '{currency}'")

    return {
        "account": row["account"].strip(),
        "ticker": ticker,
        "quantity": quantity,
        "price": price,
        "currency": currency,
    }


def load_export(path):
    """Read one custodian export. Returns (positions, rejected), with rejected as (row_number, reason) from 1.

    Raises ValueError naming the columns if a required one is missing from the header.
    """
    positions = []
    rejected = []
    with open(path, encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        header = reader.fieldnames
        if header is None:  # a file with nothing in it has no header at all
            header = []
        missing = [name for name in FIELDS if name not in header]
        if missing:
            raise ValueError(f"{path} is missing columns: {', '.join(missing)}")
        for row_number, row in enumerate(reader, start=1):
            try:
                positions.append(clean_row(row))
            except ValueError as error:
                rejected.append((row_number, str(error)))
    return positions, rejected


def write_positions(positions, path):
    """Write clean positions to path as CSV with the header account,ticker,quantity,price,currency."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        for position in positions:
            writer.writerow(position)


def write_rejects(rejected, path):
    """Write (row_number, reason) pairs to path as CSV with the header row,reason."""
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["row", "reason"])
        writer.writeheader()
        for row_number, reason in rejected:
            writer.writerow({"row": row_number, "reason": reason})


# Scratch area: this week's exports.
wednesday = "custodian/positions_2026-01-14.csv"
thursday = "custodian/positions_2026-01-15.csv"

positions, rejected = load_export(wednesday)
write_positions(positions, "clean_2026-01-14.csv")
write_rejects(rejected, "rejects_2026-01-14.csv")
print(len(positions), "accepted,", len(rejected), "rejected")
for row_number, reason in rejected:
    print(f"row {row_number}: {reason}")

try:
    load_export(thursday)
except ValueError as error:
    print("Thursday's file was refused:", error)
