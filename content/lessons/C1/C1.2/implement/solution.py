from datetime import date, timedelta

# Settlement cycles in business days. Shares and ETFs settle T+1 in the firm's markets; the Halberd Active
# Equity Fund pays redemptions T+3, as its prospectus says.
CYCLES = {"share": 1, "etf": 1, "fund": 3}


def add_business_days(day, n):
    """The ISO date n business days (Monday to Friday) after day."""
    current = date.fromisoformat(day)
    if current.weekday() >= 5:
        raise ValueError(f"trade dates must be business days, got {day}")
    if n < 0:
        raise ValueError(f"the number of business days must be zero or more, got {n}")
    counted = 0
    while counted < n:
        current += timedelta(days=1)
        if current.weekday() < 5:
            counted += 1
    return current.isoformat()


def settlement_date(trade_date, instrument, cycles):
    """The ISO settlement date of a trade, from the instrument's cycle in cycles."""
    if instrument not in cycles:
        raise ValueError(f"no settlement cycle for instrument {instrument!r}")
    return add_business_days(trade_date, cycles[instrument])


def fill_price(order, bid, ask):
    """The price at which order executes against the quote (bid, ask), or None if it does not."""
    buying = order["side"] == "buy"
    trade_at = ask if buying else bid
    kind = order["type"]
    if kind == "market":
        executes = True
    elif kind == "limit":
        executes = ask <= order["price"] if buying else bid >= order["price"]
    elif kind == "stop":
        executes = ask >= order["price"] if buying else bid <= order["price"]
    else:
        raise ValueError(f"unknown order type {kind!r}")
    return trade_at if executes else None


print(settlement_date("2026-11-19", "fund", CYCLES))
print(fill_price({"side": "sell", "type": "stop", "price": 52.00}, 47.80, 47.95))
