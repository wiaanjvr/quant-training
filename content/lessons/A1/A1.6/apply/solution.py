def to_number(raw, field):
    """Return raw[field] as a float. Raises ValueError, naming the field, if the text is not a number."""
    text = raw[field]
    try:
        return float(text)
    except ValueError as error:
        raise ValueError(f"{field} is not a number: '{text}'") from error


def clean_record(raw):
    """Return a clean, typed copy of one vendor record, with its P/E (None when EPS is not positive).

    Raises ValueError, naming the field at fault, if the record cannot be trusted.
    """
    for field in ["ticker", "currency", "price", "eps"]:
        if field not in raw:
            raise ValueError(f"missing field: {field}")

    currency = raw["currency"].strip().upper()
    if currency not in {"USD", "GBP", "EUR", "ZAR"}:
        raise ValueError(f"currency is not one the firm holds: '{currency}'")

    price = to_number(raw, "price")
    eps = to_number(raw, "eps")
    if price <= 0:
        raise ValueError(f"price must be positive, got {price}")

    if eps > 0:
        pe = price / eps
    else:
        pe = None  # a loss-making company is real; its P/E is not meaningful

    return {"ticker": raw["ticker"].strip().upper(), "currency": currency, "price": price, "eps": eps, "pe": pe}


def load_feed(raw_records):
    """Return (accepted, rejected): clean records in feed order, and (row_number, reason) for the rest."""
    accepted = []
    rejected = []
    for row_number, raw in enumerate(raw_records, start=1):
        try:
            accepted.append(clean_record(raw))
        except ValueError as error:
            rejected.append((row_number, str(error)))
    return accepted, rejected


# Scratch area: Monday's feed, exactly as the vendor sent it.
monday_feed = [
    {"ticker": "ALD", "currency": "USD", "price": "66.43", "eps": "3.70"},
    {"ticker": " bws ", "currency": "gbp", "price": "10.59", "eps": "0.32"},
    {"ticker": "CSM", "currency": "EUR", "price": "18.10", "eps": "0.49"},
    {"ticker": "HLD", "currency": "EUR", "price": "46.14", "eps": "-1.92"},
    {"ticker": "QLN", "currency": "USD", "price": "n/a", "eps": "3.81"},
    {"ticker": "VRC", "currency": "USD", "eps": "2.09"},
    {"ticker": "DNP", "currency": "ZAR", "price": "134.35", "eps": "7.27"},
    {"ticker": "OKG", "currency": "USD", "price": "0.00", "eps": "3.37"},
    {"ticker": "ELB", "currency": "USD", "price": "55.74", "eps": "-1.67"},
    {"ticker": "KSC", "currency": "AUD", "price": "164.90", "eps": "23.45"},
    {"ticker": "FNM", "currency": "EUR", "price": "28.62", "eps": "2.01"},
    {"ticker": "LKD", "currency": "USD", "price": "76.10", "eps": "4.44 "},
]

accepted, rejected = load_feed(monday_feed)
print(len(accepted), "accepted,", len(rejected), "rejected, of", len(monday_feed))
for record in accepted:
    if record["pe"] is None:
        print(f"{record['ticker']:<5}no meaningful P/E")
for row_number, reason in rejected:
    print(f"row {row_number}: {reason}")
