from datetime import date, timedelta

# Opening quotes (bid, ask) in USD on each business day, 16 to 27 November 2026.
DAYS = ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20",
        "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27"]
quotes = {
    "ELB": dict(zip(DAYS, [(55.60, 55.70), (55.10, 55.20), (54.20, 54.30), (53.95, 54.05), (54.40, 54.50),
                           (47.80, 47.95), (48.60, 48.75), (49.10, 49.25), (50.30, 50.45), (50.90, 51.05)])),
    "OKG": dict(zip(DAYS, [(56.30, 56.36), (56.10, 56.16), (55.70, 55.76), (55.40, 55.46), (55.10, 55.16),
                           (55.50, 55.56), (55.90, 55.96), (56.20, 56.26), (56.60, 56.66), (56.80, 56.86)])),
    "LKD": dict(zip(DAYS, [(75.90, 76.05), (76.40, 76.55), (77.20, 77.35), (78.10, 78.25), (78.60, 78.75),
                           (79.40, 79.55), (78.90, 79.05), (79.80, 79.95), (80.30, 80.45), (80.10, 80.25)])),
}
orders = [
    {"id": "O1", "ticker": "ELB", "side": "sell", "type": "stop", "price": 52.00, "quantity": 2000, "entered": "2026-11-16"},
    {"id": "O2", "ticker": "OKG", "side": "buy", "type": "limit", "price": 55.20, "quantity": 1500, "entered": "2026-11-16"},
    {"id": "O3", "ticker": "LKD", "side": "sell", "type": "limit", "price": 79.50, "quantity": 500, "entered": "2026-11-18"},
    {"id": "O4", "ticker": "ELB", "side": "buy", "type": "limit", "price": 46.50, "quantity": 1000, "entered": "2026-11-23"},
    {"id": "O5", "ticker": "OKG", "side": "buy", "type": "market", "price": None, "quantity": 400, "entered": "2026-11-24"},
]
opening_shares = {"ELB": 2000, "OKG": 0, "LKD": 500}
opening_cash = 180_000.00  # USD, settled, at the close on Friday 13 November 2026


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


def run_orders(orders, quotes):
    """Order id to (trade_date, price) for every order that executed."""
    fills = {}
    for order in orders:
        book = quotes[order["ticker"]]
        for day in sorted(book):
            if day < order["entered"]:
                continue
            bid, ask = book[day]
            price = fill_price(order, bid, ask)
            if price is not None:
                fills[order["id"]] = (day, price)
                break
    return fills


def positions_on(orders, fills, opening_shares, opening_cash, on_date, cycle=1):
    """Settled shares, settled cash and pending fill ids at the end of on_date."""
    shares = dict(opening_shares)
    cash = opening_cash
    pending = []
    for order in orders:
        if order["id"] not in fills:
            continue
        trade_date, price = fills[order["id"]]
        shares.setdefault(order["ticker"], 0)
        settles = add_business_days(trade_date, cycle)
        if settles <= on_date:
            signed = order["quantity"] if order["side"] == "buy" else -order["quantity"]
            shares[order["ticker"]] += signed
            cash -= signed * price
        elif trade_date <= on_date:
            pending.append(order["id"])
    return {"shares": shares, "cash": cash, "pending": sorted(pending)}


fills = run_orders(orders, quotes)
print(fills)
for day in ["2026-11-20", "2026-11-23", "2026-11-25", "2026-11-27"]:
    print(day, positions_on(orders, fills, opening_shares, opening_cash, day))
