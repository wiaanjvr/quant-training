import math

import numpy as np

from qcheck import check, expect

BASES = {"USD": 360.0, "EUR": 360.0, "GBP": 365.0, "ZAR": 365.0}
QUOTES = [
    {"name": "Treasury bill", "owed_by": "United States Treasury", "quoted": "discount", "rate": 0.0328,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
    {"name": "Time deposit", "owed_by": "Thornbury Bank", "quoted": "yield", "rate": 0.0330,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
    {"name": "Commercial paper", "owed_by": "Aldermoor Systems", "quoted": "discount", "rate": 0.0336,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
]
PRINCIPAL = 8_000_000.00


def days(q):
    return int((np.datetime64(q["maturity"]) - np.datetime64(q["start"])).astype(int))


def growth(q):
    """Money at maturity per unit invested: from the price for a discount quote, the rate for a yield quote."""
    tau = days(q) / BASES[q["currency"]]
    return 1 / (1 - q["rate"] * tau) if q["quoted"] == "discount" else 1 + q["rate"] * tau


def reference(q, principal):
    g = growth(q)
    tau = days(q) / BASES[q["currency"]]
    return {"at_maturity": principal * g, "money_market_yield": (g - 1) / tau,
            "effective_annual": math.exp(365 / days(q) * math.log(g)) - 1}


def copies(quotes):
    return [dict(q) for q in quotes]


@check("What each quote pays at maturity", concept="fin.money_market_instruments",
       feedback="A deposit pays principal x (1 + rate x tau). For a discount quote the principal buys face value at the discount price, and the face value is what is paid.")
def at_maturity(s):
    for q in QUOTES:
        expect.close(s.call("maturity_value", dict(q), PRINCIPAL), reference(q, PRINCIPAL)["at_maturity"], kind="money", what=f"maturity_value({q['name']!r} quote, 8000000.0)")


@check("The bill pays more than the deposit despite its lower quote", concept="fin.money_market_instruments",
       feedback="Compare the money, not the quoted rates: 3.28% on a discount basis is worth more than 3.30% on a yield basis over 147 days.")
def bill_beats_deposit(s):
    bill = s.call("maturity_value", dict(QUOTES[0]), PRINCIPAL)
    deposit = s.call("maturity_value", dict(QUOTES[1]), PRINCIPAL)
    expect.close(bill - deposit, 801.20, kind="money", what="maturity_value(bill) - maturity_value(deposit)")


@check("Money-market yields", concept="fin.day_count",
       feedback="A yield quote is already a money-market yield. A discount quote converts with d / (1 - d x tau), on the currency's basis.")
def yields(s):
    for q in QUOTES:
        expect.close(s.call("money_market_yield", dict(q)), reference(q, PRINCIPAL)["money_market_yield"], kind="closed_form", what=f"money_market_yield({q['name']!r} quote)")


@check("Effective annual yields compound over the actual days", concept="fin.compounding",
       feedback="Grow 1 by (1 + y x tau) over the quote's days, then raise to the power days_in_year / days: the compound annual growth rate of A1.1.")
def effective(s):
    for q in QUOTES:
        expect.close(s.call("effective_annual_yield", dict(q)), reference(q, PRINCIPAL)["effective_annual"], kind="closed_form", what=f"effective_annual_yield({q['name']!r} quote)")


@check("days_in_year is a default argument", category="edge", concept="py.default_args",
       feedback="With days_in_year=360 the exponent is 360 / days; the default stays 365.")
def days_in_year(s):
    q = QUOTES[1]
    g = growth(q)
    expect.close(s.call("effective_annual_yield", dict(q), days_in_year=360), g ** (360 / days(q)) - 1, kind="closed_form", what="effective_annual_yield(deposit, days_in_year=360)")


@check("The comparison is sorted highest first, with interest", concept="fin.time_value",
       feedback="One row per quote, ordered by effective annual yield from the highest; interest is the amount at maturity less the principal.")
def ranking(s):
    rows = s.call("compare", copies(QUOTES), PRINCIPAL)
    expect.true(isinstance(rows, list) and len(rows) == 3, "`compare(quotes, principal)` should return a list of three dicts.")
    expect.equal([r["name"] for r in rows], ["Commercial paper", "Treasury bill", "Time deposit"], what="the names in compare(...), in order")
    for row in rows:
        q = next(q for q in QUOTES if q["name"] == row["name"])
        expect.close(row["interest"], reference(q, PRINCIPAL)["at_maturity"] - PRINCIPAL, kind="money", what=f"the interest for {row['name']}")
        expect.equal(row["currency"], "USD", what=f"the currency for {row['name']}")


@check("Every line is in the letter's format and names the currency", category="quality", concept="py.functions",
       feedback="Money to the cent with separators after the currency code, the maturity date, and both yields as percentages to four decimal places.")
def lines(s):
    rows = s.call("compare", copies(QUOTES), PRINCIPAL)
    expected = {
        "Commercial paper": "Commercial paper (Aldermoor Systems): USD 8,111,286.86 on 2027-04-29, money-market yield 3.4067%, effective annual 3.4898%",
        "Treasury bill": "Treasury bill (United States Treasury): USD 8,108,601.20 on 2027-04-29, money-market yield 3.3245%, effective annual 3.4047%",
        "Time deposit": "Time deposit (Thornbury Bank): USD 8,107,800.00 on 2027-04-29, money-market yield 3.3000%, effective annual 3.3793%",
    }
    for row in rows:
        want, got = expected[row["name"]], row["line"]
        expect.true(got == want, f"The line for the {row['name'].lower()} should read `{want}`, but it reads `{got}`.")


OTHER = [
    {"name": "Sterling deposit", "owed_by": "Garrowby Bank", "quoted": "yield", "rate": 0.0322,
     "start": "2026-12-03", "maturity": "2027-06-03", "currency": "GBP"},
    {"name": "Euro bill", "owed_by": "Euro area AAA government", "quoted": "discount", "rate": 0.0212,
     "start": "2026-12-03", "maturity": "2027-03-04", "currency": "EUR"},
    {"name": "Rand paper", "owed_by": "Yarrow Provisions", "quoted": "discount", "rate": 0.0705,
     "start": "2026-12-03", "maturity": "2027-12-02", "currency": "ZAR"},
    {"name": "Dollar deposit", "owed_by": "Thornbury Bank", "quoted": "yield", "rate": 0.0333,
     "start": "2026-12-03", "maturity": "2027-06-03", "currency": "USD"},
]


@check("Hidden check", hidden=True, concept="fin.day_count",
       feedback="Quotes in other currencies and for other terms: each must use its own currency's day count, and the ranking must rest on effective annual yields, not on the quoted rates.")
def hidden_mixed(s):
    rows = s.call("compare", copies(OTHER), 1_000_000.00)
    expected = sorted(OTHER, key=lambda q: reference(q, 1.0)["effective_annual"], reverse=True)
    expect.equal([r["name"] for r in rows], [q["name"] for q in expected], what="the order of another comparison")
    for row in rows:
        q = next(q for q in OTHER if q["name"] == row["name"])
        ref = reference(q, 1_000_000.00)
        expect.close(row["at_maturity"], ref["at_maturity"], kind="money", what=f"at_maturity for {row['name']}")
        expect.close(row["money_market_yield"], ref["money_market_yield"], kind="closed_form", what=f"money_market_yield for {row['name']}")
        expect.close(row["effective_annual"], ref["effective_annual"], kind="closed_form", what=f"effective_annual for {row['name']}")


@check("Hidden check", hidden=True, category="edge", concept="fin.money_market_instruments",
       feedback="The principal is a parameter: a discount instrument's payout scales with the money invested, not with a fixed face value of 100.")
def hidden_principal(s):
    q = dict(QUOTES[2])
    expect.close(s.call("maturity_value", q, 250_000.00), reference(QUOTES[2], 250_000.00)["at_maturity"], kind="money", what="maturity_value for another principal")
