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


def year_fraction(start, end, currency):
    """Actual days from start to end over the currency's day-count basis."""
    if currency not in BASIS:
        raise ValueError(f"no day-count convention for {currency!r}")
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return days / BASIS[currency]


def future_value(principal, rate, start, end, currency):
    """principal grown at simple interest from start to end."""
    return principal * (1 + rate * year_fraction(start, end, currency))


def discount_price(discount_rate, start, end, currency, face=100.0):
    """Price of a discount-quoted instrument per face of face value."""
    return face * (1 - discount_rate * year_fraction(start, end, currency))


def discount_to_yield(discount_rate, start, end, currency):
    """Money-market yield equivalent to a discount rate."""
    return discount_rate / (1 - discount_rate * year_fraction(start, end, currency))


def maturity_value(quote, principal):
    """The money the quote pays at maturity for principal invested on its start date."""
    terms = (quote["rate"], quote["start"], quote["maturity"], quote["currency"])
    if quote["quoted"] == "yield":
        return future_value(principal, *terms)
    return principal / (discount_price(*terms) / 100)


def money_market_yield(quote):
    """The quote as a simple yield on its currency's day-count basis."""
    if quote["quoted"] == "yield":
        return quote["rate"]
    return discount_to_yield(quote["rate"], quote["start"], quote["maturity"], quote["currency"])


def effective_annual_yield(quote, days_in_year=365):
    """The money-market yield compounded to an annual rate over the quote's actual days."""
    tau = year_fraction(quote["start"], quote["maturity"], quote["currency"])
    days = (date.fromisoformat(quote["maturity"]) - date.fromisoformat(quote["start"])).days
    return (1 + money_market_yield(quote) * tau) ** (days_in_year / days) - 1


def compare(quotes, principal):
    """One dict per quote, highest effective annual yield first, each with a letter line."""
    rows = []
    for quote in quotes:
        at_maturity = maturity_value(quote, principal)
        mmy = money_market_yield(quote)
        effective = effective_annual_yield(quote)
        rows.append({
            "name": quote["name"],
            "currency": quote["currency"],
            "at_maturity": at_maturity,
            "interest": at_maturity - principal,
            "money_market_yield": mmy,
            "effective_annual": effective,
            "line": (
                f"{quote['name']} ({quote['owed_by']}): {quote['currency']} {at_maturity:,.2f} "
                f"on {quote['maturity']}, money-market yield {mmy:.4%}, effective annual {effective:.4%}"
            ),
        })
    return sorted(rows, key=lambda row: row["effective_annual"], reverse=True)


for row in compare(quotes, PRINCIPAL):
    print(row["line"])
