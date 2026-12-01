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


def trade_cost(book, order, adv, fees):
    """The fill, explicit and implicit costs, total cost in bps and participation of one order."""
    pass


def cost_sheet(books, orders, adv, fees, max_participation=0.1):
    """One row per order: its ticker, trade_cost's keys and whether to split it over days."""
    pass


for row in cost_sheet(books, orders, adv, fees) or []:
    print(row)
