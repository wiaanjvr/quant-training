def trailing_rent(receipts, month):
    """Rent received in the twelve months ending with `month`, or None if the ledger misses any of them."""
    year, number = (int(part) for part in month.split("-"))
    count = year * 12 + number - 1
    window = []
    for k in range(12):
        y, m = divmod(count - k, 12)
        window.append(f"{y:04d}-{m + 1:02d}")
    if any(label not in receipts for label in window):
        return None
    return sum(receipts[label] for label in window)


ledger = {f"2025-{m:02d}": 41_250.0 for m in range(1, 13)}
ledger["2025-07"] = 0.0          # between tenants
print(trailing_rent(ledger, "2025-12"))
