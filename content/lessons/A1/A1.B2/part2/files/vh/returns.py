"""Return calculations. Every return is a decimal: 0.10 means 10%."""


def simple_return(start_value, end_value):
    """Simple return between two values, as a decimal."""
    return (end_value - start_value) / start_value


def total_return(start_value, end_value, income=0.0):
    """Return including income received over the period, as a decimal."""
    return (end_value + income - start_value) / start_value


def chain_returns(first, second):
    """Single return equivalent to earning `first` and then `second`, as a decimal."""
    return (1 + first) * (1 + second) - 1


def annualise(period_return, days):
    """Annual return implied by `period_return` earned over `days` days (365-day year), as a decimal."""
    return (1 + period_return) ** (365 / days) - 1


if __name__ == "__main__":
    # A quick self-check. It runs only when this file is executed directly,
    # never when another file imports it.
    print("simple_return(100.0, 110.0) =", simple_return(100.0, 110.0))
