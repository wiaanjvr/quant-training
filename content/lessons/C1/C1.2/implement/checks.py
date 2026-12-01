import numpy as np

from qcheck import check, expect

CYCLES = {"share": 1, "etf": 1, "fund": 3}


def business_days_after(day, n):
    """Independent route: numpy's business-day calendar (Monday to Friday, no holidays)."""
    return str(np.busday_offset(day, n, roll="raise"))


@check("One business day after a Thursday is the Friday", concept="fin.primary_secondary",
       feedback="Count forward one calendar day at a time and count only Monday to Friday.")
def thursday(s):
    s.expect_call("add_business_days", "2026-11-19", 1, returns="2026-11-20")


@check("One business day after a Friday is the Monday", category="edge", concept="fin.primary_secondary",
       feedback="Saturday and Sunday are not business days: a Friday trade at T+1 settles on Monday.")
def friday(s):
    s.expect_call("add_business_days", "2026-11-20", 1, returns="2026-11-23")


@check("Several business days across weekends, and zero days", concept="fin.primary_secondary",
       feedback="Keep counting until n business days have passed; n = 0 is the day itself.")
def several(s):
    for day, n in [("2026-11-19", 3), ("2026-11-27", 10), ("2026-12-31", 2), ("2026-11-18", 0)]:
        s.expect_call("add_business_days", day, n, returns=business_days_after(day, n))


@check("A weekend trade date or a negative count raises ValueError", category="edge", concept="py.validation",
       feedback="Check the inputs before counting. A Saturday trade date is a broken record, and the message should say which date.")
def refuses(s):
    error = expect.raises(ValueError, s.fn("add_business_days"), "2026-11-21", 1)
    expect.true("2026-11-21" in str(error), f"The ValueError for a Saturday should name the date; its message was: {error}")
    expect.raises(ValueError, s.fn("add_business_days"), "2026-11-19", -1)


@check("Each instrument settles on its own cycle", concept="fin.primary_secondary",
       feedback="Look the instrument up in `cycles` and add that many business days to the trade date.")
def cycles(s):
    s.expect_call("settlement_date", "2026-11-19", "share", dict(CYCLES), returns="2026-11-20")
    s.expect_call("settlement_date", "2026-11-19", "fund", dict(CYCLES), returns="2026-11-24")
    s.expect_call("settlement_date", "2026-11-26", "bond", {"bond": 2}, returns="2026-11-30")


@check("An unknown instrument raises a ValueError that names it", category="edge", concept="py.validation",
       feedback="Test membership with `in` before looking the cycle up, and put the instrument in the message.")
def unknown(s):
    error = expect.raises(ValueError, s.fn("settlement_date"), "2026-11-19", "warrant", dict(CYCLES))
    expect.true("warrant" in str(error), f"The ValueError should name the instrument; its message was: {error}")


@check("Market orders buy at the ask and sell at the bid", concept="fin.order_types",
       feedback="A buyer pays the ask and a seller receives the bid, the moment the order arrives.")
def market(s):
    s.expect_call("fill_price", {"side": "buy", "type": "market", "price": None}, 55.10, 55.16, returns=55.16)
    s.expect_call("fill_price", {"side": "sell", "type": "market", "price": None}, 55.10, 55.16, returns=55.10)


@check("Limit orders execute only at the limit or better", concept="fin.order_types",
       feedback="A buy limit needs an ask at or below the limit, a sell limit a bid at or above it. A limit equal to the quote executes.")
def limits(s):
    s.expect_call("fill_price", {"side": "buy", "type": "limit", "price": 55.20}, 55.10, 55.16, returns=55.16)
    s.expect_call("fill_price", {"side": "buy", "type": "limit", "price": 55.20}, 55.40, 55.46, returns=None)
    s.expect_call("fill_price", {"side": "sell", "type": "limit", "price": 79.50}, 79.50, 79.65, returns=79.50)
    s.expect_call("fill_price", {"side": "sell", "type": "limit", "price": 79.50}, 79.40, 79.55, returns=None)


@check("A stop is triggered at its price or beyond, and executes at the quote", concept="fin.order_types",
       feedback="A sell stop is triggered when the bid is at or below the stop, then sells at that bid, however far below the stop it is. A buy stop mirrors it on the ask.")
def stops(s):
    s.expect_call("fill_price", {"side": "sell", "type": "stop", "price": 52.00}, 47.80, 47.95, returns=47.80)
    s.expect_call("fill_price", {"side": "sell", "type": "stop", "price": 52.00}, 54.40, 54.50, returns=None)
    s.expect_call("fill_price", {"side": "buy", "type": "stop", "price": 80.00}, 80.30, 80.45, returns=80.45)
    s.expect_call("fill_price", {"side": "buy", "type": "stop", "price": 80.00}, 79.80, 79.95, returns=None)


@check("Hidden check", hidden=True, category="edge", concept="fin.order_types",
       feedback="Two things: an order type the table does not define must raise ValueError, and the side decides which of bid and ask is used for every order type.")
def hidden(s):
    expect.raises(ValueError, s.fn("fill_price"), {"side": "buy", "type": "trailing", "price": 50.0}, 49.0, 49.1)
    s.expect_call("fill_price", {"side": "sell", "type": "limit", "price": 10.00}, 10.25, 10.40, returns=10.25)
    s.expect_call("fill_price", {"side": "buy", "type": "stop", "price": 10.30}, 10.25, 10.30, returns=10.30)
