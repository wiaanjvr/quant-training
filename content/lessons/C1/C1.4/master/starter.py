import csv
from datetime import date

BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
START, MID, END = "2026-10-30", "2027-01-29", "2027-04-30"

liabilities = [
    {"client": "Pemberton-Hale Family", "currency": "GBP", "amount": 2_500_000.00},
    {"client": "Brandt Family Trust", "currency": "EUR", "amount": 1_800_000.00},
    {"client": "Nkosi Family Trust", "currency": "ZAR", "amount": 25_000_000.00},
    {"client": "Iyer Family Trust", "currency": "USD", "amount": 3_200_000.00},
]


def curve_yields(path, on_date):
    """{currency: {"3M": yield, "6M": yield}} from the curve file on on_date."""
    pass


def set_aside(amount, currency, yields, start, end):
    """The money that grows to amount on end at the currency's 6M yield."""
    pass


def break_even(currency, yields, start, mid, end):
    """The rate from mid to end at which rolling 3M bills matches one 6M bill."""
    pass


def ladder(liabilities, yields, start, mid, end):
    """One dict per liability: set-aside, interest, today's 3M yield and the break-even rate."""
    pass


yields = curve_yields("yield_curves.csv", START)
for row in ladder(liabilities, yields, START, MID, END) or []:
    print(row)
