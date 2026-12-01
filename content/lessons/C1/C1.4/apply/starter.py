from datetime import date

BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}
PRINCIPAL = 8_000_000.00  # USD, the Okafor Family Trust's property money

quotes = [
    {"name": "Treasury bill", "owed_by": "United States Treasury", "quoted": "discount", "rate": 0.0328,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
    {"name": "Time deposit", "owed_by": "Thornbury Bank", "quoted": "yield", "rate": 0.0330,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
    {"name": "Commercial paper", "owed_by": "Aldermoor Systems", "quoted": "discount", "rate": 0.0336,
     "start": "2026-12-03", "maturity": "2027-04-29", "currency": "USD"},
]


# Paste year_fraction, future_value, discount_price and discount_to_yield from your Implement here.


def maturity_value(quote, principal):
    """The money the quote pays at maturity for principal invested on its start date."""
    pass


def money_market_yield(quote):
    """The quote as a simple yield on its currency's day-count basis."""
    pass


def effective_annual_yield(quote, days_in_year=365):
    """The money-market yield compounded to an annual rate over the quote's actual days."""
    pass


def compare(quotes, principal):
    """One dict per quote, highest effective annual yield first, each with a letter line."""
    pass


for row in compare(quotes, PRINCIPAL) or []:
    print(row["line"])
