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


def year_fraction(start, end, currency):
    """Actual days from start to end over the currency's day-count basis."""
    if currency not in BASIS:
        raise ValueError(f"no day-count convention for {currency!r}")
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return days / BASIS[currency]


def curve_yields(path, on_date):
    """{currency: {"3M": yield, "6M": yield}} from the curve file on on_date."""
    yields = {}
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["date"] == on_date and row["tenor"] in ("3M", "6M"):
                yields.setdefault(row["currency"], {})[row["tenor"]] = float(row["yield"])
    if not yields:
        raise ValueError(f"no curve in {path} for {on_date}")
    return yields


def set_aside(amount, currency, yields, start, end):
    """The money that grows to amount on end at the currency's 6M yield."""
    return amount / (1 + yields[currency]["6M"] * year_fraction(start, end, currency))


def break_even(currency, yields, start, mid, end):
    """The rate from mid to end at which rolling 3M bills matches one 6M bill."""
    six_month = 1 + yields[currency]["6M"] * year_fraction(start, end, currency)
    first_three = 1 + yields[currency]["3M"] * year_fraction(start, mid, currency)
    return (six_month / first_three - 1) / year_fraction(mid, end, currency)


def ladder(liabilities, yields, start, mid, end):
    """One dict per liability: set-aside, interest, today's 3M yield and the break-even rate."""
    rows = []
    for item in liabilities:
        currency = item["currency"]
        needed = set_aside(item["amount"], currency, yields, start, end)
        rows.append({
            "client": item["client"],
            "currency": currency,
            "amount": item["amount"],
            "set_aside": needed,
            "interest": item["amount"] - needed,
            "three_month": yields[currency]["3M"],
            "break_even": break_even(currency, yields, start, mid, end),
        })
    return rows


yields = curve_yields("yield_curves.csv", START)
for row in ladder(liabilities, yields, START, MID, END):
    print(f"{row['client']}: set aside {row['currency']} {row['set_aside']:,.2f} for {row['currency']} "
          f"{row['amount']:,.2f}; 3M today {row['three_month']:.3%}, break-even in January {row['break_even']:.3%}")
