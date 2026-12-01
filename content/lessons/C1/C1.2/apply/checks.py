import csv

import numpy as np

from qcheck import check, expect

CYCLES = {"share": 1, "etf": 1, "fund": 3}
OPENING = 41_250.00
PAYMENTS = {"2026-11-23": -150_000.00}


def raw_trades():
    with open("whitlock_blotter.csv", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def reference(trades, cycles, opening, payments, start, end):
    """Independent route: numpy's business-day calendar, amounts from the raw text."""
    moves = []
    for t in trades:
        sign = -1.0 if t["side"] == "BUY" else 1.0
        settles = str(np.busday_offset(t["trade_date"], cycles[t["instrument"]], roll="raise"))
        moves.append((t["trade_date"], settles, sign * float(t["quantity"]) * float(t["price"])))
    days = [str(d) for d in np.arange(np.datetime64(start), np.datetime64(end) + 1) if np.is_busday(d)]
    rows = []
    for d in days:
        paid = sum(v for k, v in payments.items() if k <= d)
        rows.append((d, opening + paid + sum(a for t, _, a in moves if t <= d), opening + paid + sum(a for _, s, a in moves if s <= d)))
    return rows


def movements(s, cycles=None):
    trades = s.call("load_blotter", "whitlock_blotter.csv")
    return s.call("cash_movements", trades, dict(cycles or CYCLES))


def compare_rows(actual, expected, what):
    expect.true(isinstance(actual, list), f"`{what}` should return a list of dicts, one per business day.")
    expect.equal([r["date"] for r in actual], [d for d, _, _ in expected], what=f"the dates in {what}")
    for row, (day, trade_view, settled_view) in zip(actual, expected):
        expect.close(row["trade_view"], trade_view, kind="money", what=f"the trade_view on {day}")
        expect.close(row["settled_view"], settled_view, kind="money", what=f"the settled_view on {day}")


@check("The blotter loads in file order with floats for quantity and price", concept="py.dicts",
       feedback="One dict per row from csv.DictReader; convert quantity and price with float() and leave the rest as text.")
def loads(s):
    trades = s.call("load_blotter", "whitlock_blotter.csv")
    expect.true(isinstance(trades, list), "`load_blotter(...)` should return a list.")
    expect.equal([t["trade_id"] for t in trades], ["T1", "T2", "T3", "T4", "T5", "T6"], what="the trade ids from load_blotter(...)")
    expect.is_type(trades[4]["quantity"], float, what="load_blotter(...)[4]['quantity']")
    expect.close(trades[4]["price"], 8.2914, kind="closed_form", what="load_blotter(...)[4]['price']")
    expect.equal(trades[4]["instrument"], "fund", what="load_blotter(...)[4]['instrument']")


@check("Each movement settles on its cycle with a signed amount", concept="fin.primary_secondary",
       feedback="Sales bring cash in (positive), purchases take it out (negative). The fund sale settles three business days after Thursday, not one.")
def movement_values(s):
    moves = movements(s)
    expect.equal([m["settles"] for m in moves], ["2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-24", "2026-11-23"], what="the settles dates from cash_movements(...)")
    expect.close(moves[4]["amount"], 153_390.90, kind="money", what="cash_movements(...)[4]['amount']")
    expect.close(moves[5]["amount"], -24_408.00, kind="money", what="cash_movements(...)[5]['amount']")


@check("The settled view on Monday 23 November shows the shortfall", concept="fin.participants",
       feedback="The custodian counts a trade only once it has settled. The fund sale had not, and the payment left that day.")
def settled_monday(s):
    value = s.call("cash_on", movements(s), OPENING, dict(PAYMENTS), "2026-11-23")
    expect.close(value, -102_190.00, kind="money", what="cash_on(movements, 41250.0, payments, '2026-11-23')")


@check("The trade-date view counts every agreed trade", concept="fin.participants",
       feedback="The firm's order system counts a trade on the day it is agreed, whether or not it has settled.")
def trade_monday(s):
    value = s.call("cash_on", movements(s), OPENING, dict(PAYMENTS), "2026-11-23", view="trade")
    expect.close(value, 51_200.90, kind="money", what="cash_on(..., '2026-11-23', view='trade')")
    value = s.call("cash_on", movements(s), OPENING, dict(PAYMENTS), "2026-11-20", view="trade")
    expect.close(value, 201_200.90, kind="money", what="cash_on(..., '2026-11-20', view='trade')")


@check("Any other view raises ValueError", category="edge", concept="py.validation",
       feedback="Only 'settled' and 'trade' mean anything. Silently treating a typo as one of them gives a confident wrong number.")
def bad_view(s):
    expect.raises(ValueError, s.fn("cash_on"), movements(s), OPENING, dict(PAYMENTS), "2026-11-23", view="custodian")


@check("The forecast has both views for every business day", concept="fin.primary_secondary",
       feedback="One row per business day from start to end, weekends skipped, each with both views at the end of that day.")
def whole_forecast(s):
    rows = s.call("forecast", movements(s), OPENING, dict(PAYMENTS), "2026-11-13", "2026-11-25")
    compare_rows(rows, reference(raw_trades(), CYCLES, OPENING, PAYMENTS, "2026-11-13", "2026-11-25"), "forecast(...)")


@check("Shortfalls are the days the settled view is negative", concept="fin.participants",
       feedback="Pick out the rows whose settled view is below zero, as (date, settled_view) tuples.")
def shortfall(s):
    rows = s.call("forecast", movements(s), OPENING, dict(PAYMENTS), "2026-11-13", "2026-11-25")
    found = s.call("shortfalls", rows)
    expect.equal(len(found), 1, what="len(shortfalls(rows))")
    expect.equal(found[0][0], "2026-11-23", what="shortfalls(rows)[0][0]")
    expect.close(found[0][1], -102_190.00, kind="money", what="shortfalls(rows)[0][1]")


@check("The trades are not changed", category="quality", concept="py.dicts")
def no_mutation(s):
    trades = s.call("load_blotter", "whitlock_blotter.csv")
    s.expect_no_mutation("cash_movements", trades, dict(CYCLES))


@check("Hidden check", hidden=True, concept="fin.primary_secondary",
       feedback="The cycles are data. With longer cycles every settlement moves, and a trade agreed near the end of the window may settle after it.")
def hidden_cycles(s):
    cycles = {"share": 2, "etf": 2, "fund": 4}
    payments = {"2026-11-24": -60_000.00, "2026-11-30": -25_000.00}
    rows = s.call("forecast", movements(s, cycles), 10_000.00, payments, "2026-11-13", "2026-11-30")
    compare_rows(rows, reference(raw_trades(), cycles, 10_000.00, payments, "2026-11-13", "2026-11-30"), "the forecast with other cycles")


@check("Hidden check", hidden=True, category="edge", concept="fin.participants",
       feedback="A forecast that starts part-way through must still include everything that settled, and every payment made, before its first day.")
def hidden_late_start(s):
    rows = s.call("forecast", movements(s), OPENING, {"2026-11-16": -5_000.00, "2026-11-23": -150_000.00}, "2026-11-19", "2026-11-24")
    compare_rows(rows, reference(raw_trades(), CYCLES, OPENING, {"2026-11-16": -5_000.00, "2026-11-23": -150_000.00}, "2026-11-19", "2026-11-24"), "a forecast starting on 19 November")
