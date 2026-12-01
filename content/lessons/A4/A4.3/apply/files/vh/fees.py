"""The annual management fee, as set out in the rate card of the client agreement."""


def fee_rate(assets):
    """Annual fee rate, as a decimal, for a portfolio of the given size.

    The whole portfolio is charged at the rate of the band it falls in:

        below 1,000,000                          1.00%
        from 1,000,000, below 5,000,000          0.75%
        from 5,000,000                           0.50%

    Raises ValueError if assets is negative.
    """
    if assets < 0:
        raise ValueError("assets cannot be negative")
    if assets >= 5_000_000:
        return 0.0050
    if assets >= 1_000_000:
        return 0.0075
    return 0.0100


def annual_fee(assets):
    """Annual fee in currency units: the assets multiplied by the rate of their band."""
    return assets * fee_rate(assets)


def household_fee(accounts):
    """Annual fee for a family whose accounts are billed together.

    `accounts` maps an account name to its value. The values are added up and the total is charged at
    the rate of the band the total falls in. The dict is not modified.
    """
    return annual_fee(sum(accounts.values()))
