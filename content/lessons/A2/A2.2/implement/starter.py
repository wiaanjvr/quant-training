class Instrument:
    """Anything a client can hold. Subclasses say how it is valued."""

    CURRENCIES = ("USD", "GBP", "EUR", "ZAR")

    def __init__(self, name, currency):
        ...

    def market_value(self):
        ...

    def return_since(self, previous_value):
        ...


class Equity(Instrument):
    def __init__(self, name, currency, quantity, price):
        ...

    def market_value(self):
        ...


class Bond(Instrument):
    def __init__(self, name, currency, face_value, clean_price, coupon_rate, days_accrued):
        ...

    def accrued_interest(self):
        ...

    def market_value(self):
        ...


class Fund(Instrument):
    def __init__(self, name, currency, units, nav):
        ...

    def market_value(self):
        ...


class Cash(Instrument):
    def __init__(self, currency, amount):
        ...

    def market_value(self):
        ...


def total_value(holdings):
    ...


# Try your classes here. Run executes this file; Submit assesses the classes.
