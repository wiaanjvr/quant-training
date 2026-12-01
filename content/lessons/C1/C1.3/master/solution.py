# Books at 15:00 on 30 October 2026: (price, quantity) levels as the feed sent them, in no order.
books = {
    "TRS": {"bids": [(8.81, 14_000), (8.82, 9_000), (8.79, 20_000), (8.80, 12_000)],
            "asks": [(8.86, 7_000), (8.84, 6_000), (8.88, 20_000), (8.85, 9_000), (8.87, 15_000)]},
    "CSM": {"bids": [(18.03, 1_800), (18.08, 1_500), (17.95, 3_000), (18.06, 2_000), (18.00, 2_500)],
            "asks": [(18.14, 2_000), (18.12, 1_200), (18.17, 2_600)]},
    "BWS": {"bids": [(10.57, 12_000), (10.58, 8_000)],
            "asks": [(10.61, 5_000), (10.62, 9_000), (10.60, 2_000)]},
    "CRA": {"bids": [(99.40, 200), (99.85, 120), (99.10, 250), (99.70, 150), (99.55, 100)],
            "asks": [(100.20, 160), (100.05, 90)]},
}
orders = [
    {"ticker": "TRS", "currency": "GBP", "side": "buy", "quantity": 25_000, "limit": 8.86},
    {"ticker": "CSM", "currency": "EUR", "side": "sell", "quantity": 9_000, "limit": None},
    {"ticker": "BWS", "currency": "GBP", "side": "buy", "quantity": 3_000, "limit": None},
    {"ticker": "CRA", "currency": "EUR", "side": "sell", "quantity": 400, "limit": 99.50},
]
# Average daily volume, shares, over the 20 business days to 30 October 2026.
adv = {"TRS": 199_228.0, "CSM": 59_308.2, "BWS": 429_297.4, "CRA": 9_968.9}
fees = {"commission_rate": 0.0010, "minimum_commission": 35.00, "stamp_duty": {"GBP": 0.005}}


def walk_book(levels, quantity):
    """(filled, volume-weighted average price) of a market order walking levels, best first."""
    filled = 0
    value = 0.0
    for price, available in levels:
        if filled == quantity:
            break
        take = min(available, quantity - filled)
        filled += take
        value += take * price
    if filled == 0:
        return 0, None
    return filled, value / filled


def trade_cost(book, order, adv, fees):
    """The fill, explicit and implicit costs, total cost in bps and participation of one order."""
    bids = sorted(book["bids"], key=lambda level: level[0], reverse=True)
    asks = sorted(book["asks"], key=lambda level: level[0])
    mid = (bids[0][0] + asks[0][0]) / 2
    buying = order["side"] == "buy"
    levels = asks if buying else bids
    limit = order["limit"]
    if limit is not None:
        levels = [(p, q) for p, q in levels if (p <= limit if buying else p >= limit)]
    filled, average = walk_book(levels, order["quantity"])
    commission = tax = implicit = 0.0
    total_bps = None
    if filled > 0:
        value = filled * average
        commission = max(fees["commission_rate"] * value, fees["minimum_commission"])
        if buying:
            tax = fees["stamp_duty"].get(order["currency"], 0.0) * value
        implicit = (average - mid) * filled if buying else (mid - average) * filled
        total_bps = (commission + tax + implicit) / (filled * mid) * 10_000
    return {
        "filled": filled,
        "unfilled": order["quantity"] - filled,
        "average_price": average,
        "mid": mid,
        "commission": commission,
        "tax": tax,
        "implicit": implicit,
        "total_bps": total_bps,
        "participation": order["quantity"] / adv,
    }


def cost_sheet(books, orders, adv, fees, max_participation=0.1):
    """One row per order: its ticker, trade_cost's keys and whether to split it over days."""
    rows = []
    for order in orders:
        ticker = order["ticker"]
        row = {"ticker": ticker}
        row.update(trade_cost(books[ticker], order, adv[ticker], fees))
        row["split"] = row["participation"] > max_participation
        rows.append(row)
    return rows


for row in cost_sheet(books, orders, adv, fees):
    print(f"{row['ticker']}: filled {row['filled']:,} (unfilled {row['unfilled']:,}), "
          f"{row['total_bps']:.1f} bps, participation {row['participation']:.1%}, split {row['split']}")
