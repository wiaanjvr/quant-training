class Security:
    """A security the firm can hold."""

    CURRENCIES = ("USD", "GBP", "EUR", "ZAR")

    def __init__(self, ticker, name, currency):
        ...

    def __repr__(self):
        ...


class Position:
    """A holding of one security."""

    def __init__(self, security, quantity, price):
        ...

    def market_value(self):
        ...

    def __repr__(self):
        ...


def position_from_row(row):
    ...


# Try your classes here. Run executes this file; Submit assesses the classes.
