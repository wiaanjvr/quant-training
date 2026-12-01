from datetime import date

# The Ashworths' school fees for 2027, GBP.
payments = [("2027-01-06", 16_000.00), ("2027-04-20", 16_000.00), ("2027-09-01", 16_500.00)]


def fees_today(payments, rate, today, basis=365):
    """Total present value on today of every (due_date, amount) payment, at simple interest."""
    pass


print(fees_today(payments, 0.032, "2026-12-01"))
