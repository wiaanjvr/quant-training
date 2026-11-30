def chain_returns(first, second):
    """Single return equivalent to earning `first` then `second`, as a decimal."""
    return (1 + first) * (1 + second) - 1


def annualise(period_return, days):
    """Annual return implied by `period_return` earned over `days` days (365-day year)."""
    return (1 + period_return) ** (365 / days) - 1


def amounts_agree(first_amount, second_amount):
    """True if two monetary amounts differ by less than half a cent."""
    return abs(first_amount - second_amount) < 0.005
