import numpy as np

from qcheck import check, expect

BASES = {"USD": 360.0, "EUR": 360.0, "GBP": 365.0, "ZAR": 365.0}
START, END = "2026-12-03", "2027-04-29"


def days(start, end):
    """Independent day count: numpy datetime64 subtraction."""
    return int((np.datetime64(end) - np.datetime64(start)).astype(int))


def tau(start, end, currency):
    return days(start, end) / BASES[currency]


@check("A USD year fraction over 147 days", concept="fin.day_count",
       feedback="Actual calendar days from start to end, divided by 360 for USD. Use / rather than //, which would give zero.")
def usd(s):
    s.expect_call("year_fraction", START, END, "USD", returns=147 / 360, tol=1e-12)


@check("Each currency uses its own basis", concept="fin.day_count",
       feedback="USD and EUR count a year as 360 days, GBP and ZAR as 365.")
def bases(s):
    for currency in ("EUR", "GBP", "ZAR"):
        s.expect_call("year_fraction", "2026-10-30", "2027-04-30", currency, returns=tau("2026-10-30", "2027-04-30", currency), tol=1e-12)
    s.expect_call("year_fraction", "2027-12-31", "2028-03-01", "GBP", returns=tau("2027-12-31", "2028-03-01", "GBP"), tol=1e-12)


@check("An unknown currency raises ValueError naming it", category="edge", concept="fin.day_count",
       feedback="A currency missing from the conventions must stop the calculation, with its name in the message, rather than borrow another currency's year.")
def unknown(s):
    error = expect.raises(ValueError, s.fn("year_fraction"), START, END, "CHF")
    expect.true("CHF" in str(error), f"The ValueError should name the currency; its message was: {error}")


@check("Future value at simple interest", concept="fin.time_value",
       feedback="Principal times (1 + rate x year fraction): interest on the principal only, paid once.")
def fv(s):
    s.expect_call("future_value", 8_000_000.00, 0.0330, START, END, "USD", returns=8_107_800.00, tol=0.005)
    s.expect_call("future_value", 2_500_000.00, 0.03241, "2026-10-30", "2027-04-30", "GBP", returns=2_500_000.00 * (1 + 0.03241 * 182 / 365), tol=0.005)


@check("Present value undoes future value", concept="fin.time_value",
       feedback="Discounting divides by (1 + rate x year fraction). Discounting what a deposit pays at its own rate gives back the principal.")
def pv(s):
    s.expect_call("present_value", 8_107_800.00, 0.0330, START, END, "USD", returns=8_000_000.00, tol=0.005)
    s.expect_call("present_value", 25_000_000.00, 0.06859, "2026-10-30", "2027-04-30", "ZAR", returns=25_000_000.00 / (1 + 0.06859 * 182 / 365), tol=0.005)


@check("Discount price per 100 of face value by default", concept="fin.money_market_instruments",
       feedback="The discount is taken from the face value: face x (1 - d x year fraction). Without a face argument, the face is 100.")
def price(s):
    s.expect_call("discount_price", 0.0328, START, END, "USD", returns=100 * (1 - 0.0328 * 147 / 360), rel=1e-12)
    s.expect_call("discount_price", 0.0336, START, END, "USD", face=8_000_000.00, returns=8_000_000.00 * (1 - 0.0336 * 147 / 360), tol=0.005)


@check("The money-market yield of a discount quote", concept="fin.money_market_instruments",
       feedback="The yield is the gain over the price paid, per year: d / (1 - d x year fraction), which is always above d.")
def mmy(s):
    s.expect_call("discount_to_yield", 0.0328, START, END, "USD", returns=0.0328 / (1 - 0.0328 * 147 / 360), rel=1e-12)


@check("The yield and the price describe the same money", category="numerical", concept="fin.money_market_instruments",
       feedback="Investing the price at the money-market yield for the same days must grow to exactly the face value.")
def consistent(s):
    for d, start, end, currency in [(0.0336, START, END, "USD"), (0.0645, "2026-11-02", "2027-11-01", "ZAR")]:
        price = s.call("discount_price", d, start, end, currency)
        y = s.call("discount_to_yield", d, start, end, currency)
        expect.close(price, 100 * (1 - d * tau(start, end, currency)), kind="closed_form", what=f"discount_price({d}, '{start}', '{end}', '{currency}')")
        expect.close(y, d / (1 - d * tau(start, end, currency)), kind="closed_form", what=f"discount_to_yield({d}, '{start}', '{end}', '{currency}')")
        expect.close(price * (1 + y * tau(start, end, currency)), 100.0, kind="closed_form", what=f"discount_price x (1 + discount_to_yield x tau) for {currency}")


@check("Hidden check", hidden=True, category="edge", concept="fin.day_count",
       feedback="Day counts must be actual calendar days, including across a year end and a leap day, on the currency's own basis.")
def hidden(s):
    for start, end, currency in [("2027-11-15", "2028-05-15", "EUR"), ("2027-12-01", "2028-03-31", "ZAR")]:
        s.expect_call("present_value", 1_000_000.00, 0.045, start, end, currency, returns=1_000_000.00 / (1 + 0.045 * tau(start, end, currency)), tol=0.005)
        s.expect_call("discount_to_yield", 0.045, start, end, currency, returns=0.045 / (1 - 0.045 * tau(start, end, currency)), rel=1e-12)
