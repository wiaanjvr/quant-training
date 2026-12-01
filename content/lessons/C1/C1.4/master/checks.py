import numpy as np
import pandas as pd
from scipy.optimize import brentq

from qcheck import check, expect

BASES = {"USD": 360.0, "EUR": 360.0, "GBP": 365.0, "ZAR": 365.0}
START, MID, END = "2026-10-30", "2027-01-29", "2027-04-30"
LIABILITIES = [
    {"client": "Pemberton-Hale Family", "currency": "GBP", "amount": 2_500_000.00},
    {"client": "Brandt Family Trust", "currency": "EUR", "amount": 1_800_000.00},
    {"client": "Nkosi Family Trust", "currency": "ZAR", "amount": 25_000_000.00},
    {"client": "Iyer Family Trust", "currency": "USD", "amount": 3_200_000.00},
]


def curve(on_date):
    frame = pd.read_csv("yield_curves.csv")
    frame = frame[(frame["date"] == on_date) & frame["tenor"].isin(["3M", "6M"])]
    return {c: dict(zip(g["tenor"], g["yield"].astype(float))) for c, g in frame.groupby("currency")}


def tau(start, end, currency):
    return int((np.datetime64(end) - np.datetime64(start)).astype(int)) / BASES[currency]


def ref_set_aside(amount, currency, yields, start, end):
    return amount / (1 + yields[currency]["6M"] * tau(start, end, currency))


def ref_break_even(currency, yields, start, mid, end):
    """Solved numerically: the rate that makes the two routes end with the same money."""
    y = yields[currency]
    target = 1 + y["6M"] * tau(start, end, currency)
    rolled = lambda f: (1 + y["3M"] * tau(start, mid, currency)) * (1 + f * tau(mid, end, currency)) - target
    return brentq(rolled, -0.5, 1.0, xtol=1e-14)


def player_curve(s, on_date=START):
    result = s.call("curve_yields", "yield_curves.csv", on_date)
    expect.true(isinstance(result, dict), "`curve_yields(...)` should return a dict from currency to {'3M': ..., '6M': ...}.")
    return result


@check("The 30 October curve loads for every currency", concept="py.numeric_types",
       feedback="Keep the rows for the date and the 3M and 6M tenors, and convert each yield with float().")
def loads(s):
    actual, expected = player_curve(s), curve(START)
    expect.equal(sorted(actual), sorted(expected), what="the currencies in curve_yields(...)")
    for currency, tenors in expected.items():
        for tenor, value in tenors.items():
            expect.close(actual[currency][tenor], value, kind="closed_form", what=f"curve_yields(...)['{currency}']['{tenor}']")


@check("Any date loads, and a date with no curve raises ValueError", category="edge", concept="fin.day_count",
       feedback="The date is a parameter. A weekend has no curve: raise ValueError naming the date rather than return an empty dict.")
def dates(s):
    actual, expected = player_curve(s, "2025-06-30"), curve("2025-06-30")
    expect.close(actual["ZAR"]["6M"], expected["ZAR"]["6M"], kind="closed_form", what="curve_yields(..., '2025-06-30')['ZAR']['6M']")
    error = expect.raises(ValueError, s.fn("curve_yields"), "yield_curves.csv", "2026-10-31")
    expect.true("2026-10-31" in str(error), f"The ValueError should name the date; its message was: {error}")


@check("Each set-aside grows to the payment at the 6M yield", concept="fin.time_value",
       feedback="Discount the payment at the currency's 6M yield over the actual days on its own basis: amount / (1 + y x tau).")
def set_asides(s):
    yields = curve(START)
    for item in LIABILITIES:
        value = s.call("set_aside", item["amount"], item["currency"], yields, START, END)
        expect.close(value, ref_set_aside(item["amount"], item["currency"], yields, START, END), kind="money", what=f"set_aside({item['amount']}, '{item['currency']}', ...)")


@check("Break-even rates for all four currencies", concept="fin.time_value",
       feedback="Write what one unit becomes on each route and set them equal: (1 + y3 x tau1) x (1 + f x tau2) = 1 + y6 x tau, then solve for f.")
def break_evens(s):
    yields = curve(START)
    for currency in ("GBP", "EUR", "ZAR", "USD"):
        value = s.call("break_even", currency, yields, START, MID, END)
        expect.close(value, ref_break_even(currency, yields, START, MID, END), kind="rate", what=f"break_even('{currency}', ...)")


@check("Rolling at the break-even pays what the 6M bill pays", category="numerical", concept="fin.day_count",
       feedback="Each of the three year fractions uses the currency's basis and its own dates: 30 October to 29 January, 29 January to 30 April, and the whole six months.")
def consistent(s):
    yields = curve(START)
    for currency in ("EUR", "ZAR"):
        f = s.call("break_even", currency, yields, START, MID, END)
        expect.close(f, ref_break_even(currency, yields, START, MID, END), kind="rate", what=f"break_even('{currency}', ...)")
        rolled = (1 + yields[currency]["3M"] * tau(START, MID, currency)) * (1 + f * tau(MID, END, currency))
        expect.close(rolled, 1 + yields[currency]["6M"] * tau(START, END, currency), kind="closed_form", what=f"one {currency} unit rolled at your break-even")


@check("The ladder: one row per family, in order", concept="fin.money_market_instruments",
       feedback="Each row repeats the client, currency and amount, and adds the set-aside, the interest it earns, today's 3M yield and the break-even.")
def whole_ladder(s):
    yields = curve(START)
    rows = s.call("ladder", [dict(i) for i in LIABILITIES], yields, START, MID, END)
    expect.true(isinstance(rows, list) and len(rows) == 4, "`ladder(...)` should return a list with one dict per liability.")
    expect.equal([r["client"] for r in rows], [i["client"] for i in LIABILITIES], what="the clients in ladder(...)")
    for row, item in zip(rows, LIABILITIES):
        expected = ref_set_aside(item["amount"], item["currency"], yields, START, END)
        expect.equal(row["currency"], item["currency"], what=f"the currency for {item['client']}")
        expect.close(row["interest"], item["amount"] - expected, kind="money", what=f"the interest for {item['client']}")
        expect.close(row["three_month"], yields[item["currency"]]["3M"], kind="closed_form", what=f"three_month for {item['client']}")
        expect.close(row["break_even"], ref_break_even(item["currency"], yields, START, MID, END), kind="rate", what=f"break_even for {item['client']}")


@check("The inputs are not changed", category="quality", concept="py.default_args")
def no_mutation(s):
    s.expect_no_mutation("ladder", [dict(i) for i in LIABILITIES], curve(START), START, MID, END)


@check("Hidden check", hidden=True, concept="fin.day_count",
       feedback="Another date and other periods: every year fraction must come from the dates passed in and the currency's own basis, never from fixed day counts.")
def hidden_dates(s):
    start, mid, end = "2025-06-30", "2025-09-29", "2025-12-30"
    yields = curve(start)
    for currency in ("USD", "GBP"):
        expect.close(s.call("break_even", currency, yields, start, mid, end), ref_break_even(currency, yields, start, mid, end), kind="rate", what=f"the break-even for {currency} on another date")
        expect.close(s.call("set_aside", 1_000_000.00, currency, yields, start, end), ref_set_aside(1_000_000.00, currency, yields, start, end), kind="money", what=f"the set-aside for {currency} on another date")


@check("Hidden check", hidden=True, category="edge", concept="fin.time_value",
       feedback="The yields are data passed in: a curve in which the 6M yield is below the 3M yield gives a break-even below both, and the set-aside must use the 6M yield, not the 3M.")
def hidden_inverted(s):
    yields = {"EUR": {"3M": 0.031, "6M": 0.0285}, "ZAR": {"3M": 0.072, "6M": 0.0695}}
    for currency in ("EUR", "ZAR"):
        expect.close(s.call("break_even", currency, yields, START, MID, END), ref_break_even(currency, yields, START, MID, END), kind="rate", what=f"the break-even for an inverted {currency} curve")
        expect.close(s.call("set_aside", 500_000.00, currency, yields, START, END), ref_set_aside(500_000.00, currency, yields, START, END), kind="money", what=f"the set-aside for an inverted {currency} curve")
