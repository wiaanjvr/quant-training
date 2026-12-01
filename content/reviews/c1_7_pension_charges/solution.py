def charge_gap(amount, gross_return, charge_now, charge_new, years):
    """(value_now, value_new, gap): both values after charges and how much more the new one leaves."""
    value_now = amount * ((1 + gross_return) * (1 - charge_now)) ** years
    value_new = amount * ((1 + gross_return) * (1 - charge_new)) ** years
    return value_now, value_new, value_new - value_now


print(charge_gap(84_000, 0.05, 0.0075, 0.0020, 25))
