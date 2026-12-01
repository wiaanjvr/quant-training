def trailing_rent(receipts, month):
    """Rent received in the twelve months ending with `month`, or None if the ledger misses any of them."""
    ...


ledger = {f"2025-{m:02d}": 41_250.0 for m in range(1, 13)}
ledger["2025-07"] = 0.0          # between tenants
print(trailing_rent(ledger, "2025-12"))
