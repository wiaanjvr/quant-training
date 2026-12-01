import numpy as np

from qcheck import check, expect

DAYS = ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20",
        "2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27"]
QUOTES = {
    "ELB": dict(zip(DAYS, [(55.60, 55.70), (55.10, 55.20), (54.20, 54.30), (53.95, 54.05), (54.40, 54.50),
                           (47.80, 47.95), (48.60, 48.75), (49.10, 49.25), (50.30, 50.45), (50.90, 51.05)])),
    "OKG": dict(zip(DAYS, [(56.30, 56.36), (56.10, 56.16), (55.70, 55.76), (55.40, 55.46), (55.10, 55.16),
                           (55.50, 55.56), (55.90, 55.96), (56.20, 56.26), (56.60, 56.66), (56.80, 56.86)])),
    "LKD": dict(zip(DAYS, [(75.90, 76.05), (76.40, 76.55), (77.20, 77.35), (78.10, 78.25), (78.60, 78.75),
                           (79.40, 79.55), (78.90, 79.05), (79.80, 79.95), (80.30, 80.45), (80.10, 80.25)])),
}
ORDERS = [
    {"id": "O1", "ticker": "ELB", "side": "sell", "type": "stop", "price": 52.00, "quantity": 2000, "entered": "2026-11-16"},
    {"id": "O2", "ticker": "OKG", "side": "buy", "type": "limit", "price": 55.20, "quantity": 1500, "entered": "2026-11-16"},
    {"id": "O3", "ticker": "LKD", "side": "sell", "type": "limit", "price": 79.50, "quantity": 500, "entered": "2026-11-18"},
    {"id": "O4", "ticker": "ELB", "side": "buy", "type": "limit", "price": 46.50, "quantity": 1000, "entered": "2026-11-23"},
    {"id": "O5", "ticker": "OKG", "side": "buy", "type": "market", "price": None, "quantity": 400, "entered": "2026-11-24"},
]
OPENING = {"ELB": 2000, "OKG": 0, "LKD": 500}
CASH = 180_000.00


def reference_fills(orders, quotes):
    """Day by day across every order at once (a different loop order from the brief's)."""
    fills, live = {}, {o["id"]: o for o in orders}
    days = sorted({d for book in quotes.values() for d in book})
    for d in days:
        for oid, o in list(live.items()):
            if d < o["entered"] or d not in quotes[o["ticker"]]:
                continue
            bid, ask = quotes[o["ticker"]][d]
            buy = o["side"] == "buy"
            if o["type"] == "market":
                hit = True
            elif o["type"] == "limit":
                hit = ask <= o["price"] if buy else bid >= o["price"]
            else:
                hit = ask >= o["price"] if buy else bid <= o["price"]
            if hit:
                fills[oid] = (d, ask if buy else bid)
                del live[oid]
    return fills


def reference_positions(orders, fills, opening, cash, on_date, cycle):
    shares = dict(opening)
    pending = []
    for o in orders:
        if o["id"] not in fills:
            continue
        d, p = fills[o["id"]]
        shares.setdefault(o["ticker"], 0)
        settles = str(np.busday_offset(d, cycle, roll="raise"))
        q = o["quantity"] if o["side"] == "buy" else -o["quantity"]
        if settles <= on_date:
            shares[o["ticker"]] += q
            cash -= q * p
        elif d <= on_date:
            pending.append(o["id"])
    return {"shares": shares, "cash": cash, "pending": sorted(pending)}


def run(s):
    orders, quotes = copies()
    result = s.call("run_orders", orders, quotes)
    expect.true(isinstance(result, dict), "`run_orders(orders, quotes)` should return a dict from order id to (trade_date, price).")
    return result


def copies():
    return [dict(o) for o in ORDERS], {t: dict(b) for t, b in QUOTES.items()}


def compare_fills(actual, expected, what):
    expect.true(isinstance(actual, dict), f"`{what}` should return a dict from order id to (trade_date, price).")
    expect.equal(sorted(actual), sorted(expected), what=f"the order ids in {what}")
    for oid, (day, price) in expected.items():
        expect.equal(actual[oid][0], day, what=f"{what}['{oid}'][0], the trade date")
        expect.close(actual[oid][1], price, kind="closed_form", what=f"{what}['{oid}'][1], the price")


def compare_positions(actual, expected, what):
    expect.true(isinstance(actual, dict), f"`{what}` should return a dict with 'shares', 'cash' and 'pending'.")
    expect.equal(sorted(actual["shares"]), sorted(expected["shares"]), what=f"the tickers in {what}['shares']")
    for ticker, n in expected["shares"].items():
        expect.close(actual["shares"][ticker], n, kind="closed_form", what=f"{what}['shares']['{ticker}']")
    expect.close(actual["cash"], expected["cash"], kind="money", what=f"{what}['cash']")
    expect.equal(list(actual["pending"]), expected["pending"], what=f"{what}['pending']")


@check("Every order that executes, on the right day at the right price", concept="fin.order_types",
       feedback="Test each order against its own ticker's quotes in date order and stop at the first quote that meets its condition.")
def fills(s):
    orders, quotes = copies()
    compare_fills(s.call("run_orders", orders, quotes), reference_fills(ORDERS, QUOTES), "run_orders(orders, quotes)")


@check("The stop sells into Monday's gap, below its stop price", concept="fin.order_types",
       feedback="Once the bid is at or below the stop, the order sells at that bid. On the morning after the weekend the bid was 47.80.")
def stop_gap(s):
    result = run(s)
    expect.true("O1" in result, "The Elmstead stop (O1) should have executed.")
    expect.equal(result["O1"][0], "2026-11-23", what="run_orders(...)['O1'][0]")
    expect.close(result["O1"][1], 47.80, kind="closed_form", what="run_orders(...)['O1'][1]")


@check("An order whose condition is never met does not execute", category="edge", concept="fin.order_types",
       feedback="A buy limit needs an ask at or below its limit. If no live quote offers that, the order is absent from the result.")
def never(s):
    expect.true("O4" not in run(s), "O4, a buy limit at 46.50, never met an ask that low and should be absent.")


@check("No order executes before its entered date", category="edge", concept="fin.order_types",
       feedback="An order is live from its entered date. A market order entered on 24 November cannot use the quote of the 16th.")
def entered(s):
    result = run(s)
    expect.true("O5" in result, "The market order O5 should have executed.")
    expect.equal(result["O5"][0], "2026-11-24", what="run_orders(...)['O5'][0]")


@check("On Friday 20 November the Oakhaven purchase is pending", concept="fin.participants",
       feedback="A trade agreed on Friday settles on Monday. Until then the custodian shows neither the shares nor the cash leaving.")
def friday(s):
    fills = reference_fills(ORDERS, QUOTES)
    orders, _ = copies()
    result = s.call("positions_on", orders, dict(fills), dict(OPENING), CASH, "2026-11-20")
    compare_positions(result, {"shares": {"ELB": 2000, "OKG": 0, "LKD": 500}, "cash": 180_000.00, "pending": ["O2"]}, "positions_on(..., '2026-11-20')")


@check("Shares and cash move on the settlement date", concept="fin.primary_secondary",
       feedback="On each fill's settlement date, a buy adds shares and pays quantity times price; a sell does the opposite.")
def later(s):
    fills = reference_fills(ORDERS, QUOTES)
    for day in ["2026-11-23", "2026-11-25", "2026-11-27"]:
        orders, _ = copies()
        result = s.call("positions_on", orders, dict(fills), dict(OPENING), CASH, day)
        compare_positions(result, reference_positions(ORDERS, fills, OPENING, CASH, day, 1), f"positions_on(..., '{day}')")


@check("The final settled cash is USD 210,376.00", concept="fin.participants",
       feedback="Add up every settled sale and subtract every settled purchase, each at its own fill price.")
def final_cash(s):
    fills = reference_fills(ORDERS, QUOTES)
    orders, _ = copies()
    result = s.call("positions_on", orders, dict(fills), dict(OPENING), CASH, "2026-11-27")
    expect.close(result["cash"], 210_376.00, kind="money", what="positions_on(..., '2026-11-27')['cash']")


@check("The inputs are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    orders, quotes = copies()
    s.expect_no_mutation("run_orders", orders, quotes)
    fills = reference_fills(ORDERS, QUOTES)
    s.expect_no_mutation("positions_on", [dict(o) for o in ORDERS], dict(fills), dict(OPENING), CASH, "2026-11-25")


D = ["2026-12-03", "2026-12-04", "2026-12-07", "2026-12-08"]
OTHER_QUOTES = {
    "AAA": dict(zip(D, [(10.00, 10.05), (10.40, 10.45), (11.20, 11.30), (11.00, 11.10)])),
    "BBB": dict(zip(D, [(20.00, 20.10), (19.50, 19.60), (21.40, 21.50), (21.00, 21.10)])),
}
OTHER_ORDERS = [
    {"id": "H1", "ticker": "AAA", "side": "buy", "type": "stop", "price": 10.80, "quantity": 300, "entered": "2026-12-03"},
    {"id": "H2", "ticker": "BBB", "side": "sell", "type": "limit", "price": 21.00, "quantity": 200, "entered": "2026-12-03"},
    {"id": "H3", "ticker": "BBB", "side": "buy", "type": "limit", "price": 20.00, "quantity": 100, "entered": "2026-12-07"},
    {"id": "H4", "ticker": "AAA", "side": "sell", "type": "market", "price": None, "quantity": 50, "entered": "2026-12-04"},
]


@check("Hidden check", hidden=True, concept="fin.order_types",
       feedback="Other quotes and orders: a buy stop that the price jumps over buys at the ask it jumped to; a sell limit fills at a better bid when one appears; an order is never filled from a quote before it was entered.")
def hidden_other(s):
    orders = [dict(o) for o in OTHER_ORDERS]
    quotes = {t: dict(b) for t, b in OTHER_QUOTES.items()}
    compare_fills(s.call("run_orders", orders, quotes), reference_fills(OTHER_ORDERS, OTHER_QUOTES), "run_orders on other orders")


@check("Hidden check", hidden=True, category="edge", concept="fin.primary_secondary",
       feedback="The cycle is a parameter: with a two-day cycle every settlement moves a business day later. A ticker that was not in the opening positions still appears once it has a fill.")
def hidden_cycle(s):
    fills = reference_fills(OTHER_ORDERS, OTHER_QUOTES)
    for day in ["2026-12-04", "2026-12-08", "2026-12-09"]:
        result = s.call("positions_on", [dict(o) for o in OTHER_ORDERS], dict(fills), {"AAA": 100}, 5_000.00, day, cycle=2)
        compare_positions(result, reference_positions(OTHER_ORDERS, fills, {"AAA": 100}, 5_000.00, day, 2), "the positions with a two-day cycle")
