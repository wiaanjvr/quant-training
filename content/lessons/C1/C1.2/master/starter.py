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


def run_orders(orders, quotes):
    """Order id to (trade_date, price) for every order that executed."""
    pass


def positions_on(orders, fills, opening_shares, opening_cash, on_date, cycle=1):
    """Settled shares, settled cash and pending fill ids at the end of on_date."""
    pass


fills = run_orders(orders, quotes)
print(fills)
print(positions_on(orders, fills, opening_shares, opening_cash, "2026-11-20"))
