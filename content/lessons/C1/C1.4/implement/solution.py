from datetime import date

# Money-market day-count bases: ACT/360 for USD and EUR, ACT/365 for GBP and ZAR.
BASIS = {"USD": 360, "EUR": 360, "GBP": 365, "ZAR": 365}


def year_fraction(start, end, currency):
    """Actual days from start to end over the currency's day-count basis."""
    if currency not in BASIS:
        raise ValueError(f"no day-count convention for {currency!r}")
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return days / BASIS[currency]


def future_value(principal, rate, start, end, currency):
    """principal grown at simple interest from start to end."""
    return principal * (1 + rate * year_fraction(start, end, currency))


def present_value(amount, rate, start, end, currency):
    """amount paid on end, discounted at simple interest to start."""
    return amount / (1 + rate * year_fraction(start, end, currency))


def discount_price(discount_rate, start, end, currency, face=100.0):
    """Price of a discount-quoted instrument per face of face value."""
    return face * (1 - discount_rate * year_fraction(start, end, currency))


def discount_to_yield(discount_rate, start, end, currency):
    """Money-market yield equivalent to a discount rate."""
    return discount_rate / (1 - discount_rate * year_fraction(start, end, currency))


print(year_fraction("2026-12-03", "2027-04-29", "USD"))
print(future_value(8_000_000.00, 0.0330, "2026-12-03", "2027-04-29", "USD"))
print(discount_price(0.0328, "2026-12-03", "2027-04-29", "USD"))
print(discount_to_yield(0.0328, "2026-12-03", "2027-04-29", "USD"))
