import csv


def load_prices(path):
    """fund_id -> {date: (nav, market_price or None)}."""
    prices = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            price = float(row["market_price"]) if row["market_price"] else None
            prices.setdefault(row["fund_id"], {})[row["date"]] = (float(row["nav"]), price)
    return prices


def load_index(path):
    """date -> index level."""
    with open(path, newline="", encoding="utf-8") as handle:
        return {row["date"]: float(row["level"]) for row in csv.DictReader(handle)}


def memo(amount, gross, fund_ids, prices, index, quotes, start, end, years=30):
    """Per fund: drag, entry, exit, final and cost; and the funds ranked by final value."""
    pass


# Bid and ask on the exchange, 30 October 2026, USD. MWEF and HAEF deal at NAV.
quotes = {"MWEI": (59.3520, 59.3758)}

prices = load_prices("fund_prices.csv")
index = load_index("index.csv")
print(memo(1_000_000, 0.06, ["MWEI", "MWEF", "HAEF"], prices, index, quotes, "2023-11-01", "2026-10-30"))
