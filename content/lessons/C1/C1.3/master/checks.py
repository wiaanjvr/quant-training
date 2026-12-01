import copy

from qcheck import check, expect

BOOKS = {
    "TRS": {"bids": [(8.81, 14_000), (8.82, 9_000), (8.79, 20_000), (8.80, 12_000)],
            "asks": [(8.86, 7_000), (8.84, 6_000), (8.88, 20_000), (8.85, 9_000), (8.87, 15_000)]},
    "CSM": {"bids": [(18.03, 1_800), (18.08, 1_500), (17.95, 3_000), (18.06, 2_000), (18.00, 2_500)],
            "asks": [(18.14, 2_000), (18.12, 1_200), (18.17, 2_600)]},
    "BWS": {"bids": [(10.57, 12_000), (10.58, 8_000)],
            "asks": [(10.61, 5_000), (10.62, 9_000), (10.60, 2_000)]},
    "CRA": {"bids": [(99.40, 200), (99.85, 120), (99.10, 250), (99.70, 150), (99.55, 100)],
            "asks": [(100.20, 160), (100.05, 90)]},
}
ORDERS = [
    {"ticker": "TRS", "currency": "GBP", "side": "buy", "quantity": 25_000, "limit": 8.86},
    {"ticker": "CSM", "currency": "EUR", "side": "sell", "quantity": 9_000, "limit": None},
    {"ticker": "BWS", "currency": "GBP", "side": "buy", "quantity": 3_000, "limit": None},
    {"ticker": "CRA", "currency": "EUR", "side": "sell", "quantity": 400, "limit": 99.50},
]
ADV = {"TRS": 199_228.0, "CSM": 59_308.2, "BWS": 429_297.4, "CRA": 9_968.9}
FEES = {"commission_rate": 0.0010, "minimum_commission": 35.00, "stamp_duty": {"GBP": 0.005}}


def reference(book, order, adv, fees):
    """Share by share: every displayed share that the order may take, best first, then the formulas."""
    buy = order["side"] == "buy"
    best_bid = max(p for p, _ in book["bids"])
    best_ask = min(p for p, _ in book["asks"])
    mid = (best_bid + best_ask) / 2
    side = book["asks"] if buy else book["bids"]
    shares = sorted((p for p, q in side for _ in range(q)), reverse=not buy)
    if order["limit"] is not None:
        shares = [p for p in shares if (p <= order["limit"] if buy else p >= order["limit"])]
    taken = shares[: order["quantity"]]
    filled = len(taken)
    out = {"filled": filled, "unfilled": order["quantity"] - filled, "mid": mid, "participation": order["quantity"] / adv}
    if not filled:
        out.update(average_price=None, commission=0.0, tax=0.0, implicit=0.0, total_bps=None)
        return out
    value = sum(taken)
    out["average_price"] = value / filled
    out["commission"] = max(fees["commission_rate"] * value, fees["minimum_commission"])
    out["tax"] = fees["stamp_duty"].get(order["currency"], 0.0) * value if buy else 0.0
    out["implicit"] = value - filled * mid if buy else filled * mid - value
    out["total_bps"] = (out["commission"] + out["tax"] + out["implicit"]) / (filled * mid) * 10_000
    return out


def cost_of(s, ticker, order=None, books=None, fees=None):
    order = order or next(o for o in ORDERS if o["ticker"] == ticker)
    books = books or BOOKS
    result = s.call("trade_cost", copy.deepcopy(books[ticker]), dict(order), ADV.get(ticker, 10_000.0), copy.deepcopy(fees or FEES))
    expect.true(isinstance(result, dict), "`trade_cost(...)` should return a dict.")
    return result, reference(books[ticker], order, ADV.get(ticker, 10_000.0), fees or FEES)


def compare(actual, expected, keys, what):
    for key in keys:
        if key not in actual:
            expect.true(False, f"`{what}` has no key {key!r}.")
        if expected[key] is None:
            expect.equal(actual[key], None, what=f"{what}['{key}']")
        elif key in ("filled", "unfilled"):
            expect.equal(actual[key], expected[key], what=f"{what}['{key}']")
        elif key in ("commission", "tax", "implicit"):
            expect.close(actual[key], expected[key], kind="money", what=f"{what}['{key}']")
        else:
            expect.close(actual[key], expected[key], kind="closed_form", what=f"{what}['{key}']")


@check("A limit buy fills only up to its limit", concept="fin.order_types",
       feedback="Sort the asks lowest first and stop at the last level at or below the limit. What is left over stays unfilled.")
def limit_buy(s):
    actual, expected = cost_of(s, "TRS")
    compare(actual, expected, ["filled", "unfilled", "average_price", "mid"], "trade_cost(books['TRS'], orders[0], ...)")


@check("A market sale walks the bids in price order, not feed order", concept="fin.order_book",
       feedback="The feed sends levels in no order. Sort the bids highest first before walking them.")
def market_sell(s):
    actual, expected = cost_of(s, "CSM")
    compare(actual, expected, ["filled", "unfilled", "average_price", "mid"], "trade_cost(books['CSM'], orders[1], ...)")


@check("Commission is a rate on value with a minimum", concept="fin.trading_costs",
       feedback="Commission is the rate times the value filled, but never less than the minimum for an order that fills anything.")
def commission(s):
    for ticker in ("BWS", "CRA", "CSM"):
        actual, expected = cost_of(s, ticker)
        compare(actual, expected, ["commission"], f"trade_cost(books['{ticker}'], ...)")


@check("Stamp duty is paid on purchases of GBP shares only", concept="fin.trading_costs",
       feedback="Tax applies to purchases in a currency listed in the stamp duty schedule, on the value filled. Sales pay none.")
def tax(s):
    for ticker in ("TRS", "BWS", "CSM"):
        actual, expected = cost_of(s, ticker)
        compare(actual, expected, ["tax"], f"trade_cost(books['{ticker}'], ...)")


@check("The implicit cost is measured against the mid", concept="fin.bid_ask_spread",
       feedback="For a buy, (average - mid) x filled; for a sale, (mid - average) x filled. Both are positive when the trade gave something up.")
def implicit(s):
    for ticker in ("TRS", "CSM", "CRA"):
        actual, expected = cost_of(s, ticker)
        compare(actual, expected, ["implicit"], f"trade_cost(books['{ticker}'], ...)")


@check("The total cost in basis points, and participation", concept="fin.liquidity",
       feedback="Add commission, tax and implicit cost, and divide by the filled quantity valued at the mid. Participation uses the whole order, filled or not.")
def totals(s):
    for ticker in ("TRS", "BWS"):
        actual, expected = cost_of(s, ticker)
        compare(actual, expected, ["total_bps", "participation"], f"trade_cost(books['{ticker}'], ...)")


@check("The sheet has one row per order, flagging those above the cap", concept="fin.liquidity",
       feedback="Each row is the ticker, every key of trade_cost and split; split is True when participation is above the cap.")
def sheet(s):
    rows = s.call("cost_sheet", copy.deepcopy(BOOKS), [dict(o) for o in ORDERS], dict(ADV), copy.deepcopy(FEES))
    expect.true(isinstance(rows, list) and len(rows) == 4, "`cost_sheet(...)` should return a list with one dict per order.")
    expect.equal([r["ticker"] for r in rows], ["TRS", "CSM", "BWS", "CRA"], what="the tickers in cost_sheet(...)")
    expect.equal([r["split"] for r in rows], [True, True, False, False], what="the split flags in cost_sheet(...)")
    rows = s.call("cost_sheet", copy.deepcopy(BOOKS), [dict(o) for o in ORDERS], dict(ADV), copy.deepcopy(FEES), max_participation=0.15)
    expect.equal([r["split"] for r in rows], [False, True, False, False], what="the split flags with max_participation=0.15")


@check("The books are not changed", category="quality", concept="py.sorting_keys",
       feedback="Sort a copy with sorted(); list.sort() reorders the caller's book in place.")
def no_mutation(s):
    s.expect_no_mutation("cost_sheet", copy.deepcopy(BOOKS), [dict(o) for o in ORDERS], dict(ADV), copy.deepcopy(FEES))


@check("Hidden check", hidden=True, category="edge", concept="fin.trading_costs",
       feedback="An order whose limit is not reached fills nothing: no average price, no costs and no total, and the whole quantity is unfilled.")
def hidden_nothing(s):
    order = {"ticker": "TRS", "currency": "GBP", "side": "buy", "quantity": 5_000, "limit": 8.83}
    actual, expected = cost_of(s, "TRS", order)
    compare(actual, expected, ["filled", "unfilled", "average_price", "commission", "tax", "implicit", "total_bps"], "trade_cost on an order whose limit is not reached")


@check("Hidden check", hidden=True, concept="fin.trading_costs",
       feedback="Explicit costs depend on the side and the currency: a sale of taxed-currency shares pays no stamp duty, a purchase in an untaxed currency pays none, and a small order pays the minimum commission.")
def hidden_fees(s):
    fees = {"commission_rate": 0.0008, "minimum_commission": 20.00, "stamp_duty": {"GBP": 0.005, "ZAR": 0.0025}}
    books = {"AAA": {"bids": [(50.10, 300), (50.20, 100), (49.90, 500)], "asks": [(50.35, 80), (50.30, 60), (50.50, 400)]}}
    for order in [
        {"ticker": "AAA", "currency": "GBP", "side": "sell", "quantity": 350, "limit": None},
        {"ticker": "AAA", "currency": "EUR", "side": "buy", "quantity": 100, "limit": None},
        {"ticker": "AAA", "currency": "ZAR", "side": "buy", "quantity": 500, "limit": 50.40},
    ]:
        actual, expected = cost_of(s, "AAA", order, books, fees)
        compare(actual, expected, ["filled", "average_price", "commission", "tax", "implicit", "total_bps"], f"trade_cost on a {order['currency']} {order['side']}")
