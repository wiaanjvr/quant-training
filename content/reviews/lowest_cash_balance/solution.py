def lowest_balance(opening_balance, flows):
    """Lowest balance reached, counting the opening balance, as daily flows are applied in order."""
    balance = opening_balance
    lowest = opening_balance
    for flow in flows:
        balance += flow
        if balance < lowest:
            lowest = balance
    return lowest


def first_overdrawn_day(opening_balance, flows):
    """Number (from 1) of the first day the balance ends below zero, or None if it never does."""
    balance = opening_balance
    day = 0
    for flow in flows:
        day += 1
        balance += flow
        if balance < 0:
            return day
    return None
