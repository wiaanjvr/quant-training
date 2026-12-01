import math

CURRENCIES = {"USD", "GBP", "EUR", "ZAR"}


def clean_instruction(row):
    """One withdrawal instruction, cleaned and typed. Raises ValueError(reason) if it is unusable."""
    account = row["account"].strip().upper()
    currency = row["currency"].strip().upper()
    if account == "":
        raise ValueError("missing account")
    if currency not in CURRENCIES:
        raise ValueError("unknown currency")
    try:
        amount = float(row["amount"].replace(",", "").strip())
    except ValueError as error:
        raise ValueError("bad amount") from error
    if not math.isfinite(amount):
        raise ValueError("bad amount")
    if amount <= 0:
        raise ValueError("non-positive amount")
    return {"account": account, "amount": amount, "currency": currency}


def split_instructions(rows):
    """Sort instructions into (ready, held): clean records, and (position, reason) for each failure."""
    ready = []
    held = []
    for position, row in enumerate(rows, start=1):
        try:
            ready.append(clean_instruction(row))
        except ValueError as error:
            held.append((position, str(error)))
    return ready, held
