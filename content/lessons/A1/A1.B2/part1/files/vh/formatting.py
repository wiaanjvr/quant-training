"""Report formatting. Calculations stay in decimals; these functions turn the result into text."""


def as_percent(value, places=2):
    """A decimal as a percentage: as_percent(0.0735) is '7.35%'."""
    return f"{value:.{places}%}"


def as_money(amount, currency="USD"):
    """An amount with its currency and thousands separators: as_money(1250000.5) is 'USD 1,250,000.50'."""
    return f"{currency} {amount:,.2f}"
