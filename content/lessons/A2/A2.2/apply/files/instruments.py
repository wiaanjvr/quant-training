"""The firm's instrument library. Research, risk and client reporting import it: extend it, do not edit it."""

from abc import ABC, abstractmethod


class Instrument(ABC):
    """Anything a client can hold. Subclasses say how it is valued."""

    CURRENCIES = ("USD", "GBP", "EUR", "ZAR")

    def __init__(self, name, currency):
        if currency not in self.CURRENCIES:
            raise ValueError(f"unknown currency {currency!r}: the firm deals in {', '.join(self.CURRENCIES)}")
        self.name = name
        self._currency = currency

    @property
    def currency(self):
        """The currency the instrument is valued in. Fixed for the life of the object."""
        return self._currency

    @abstractmethod
    def market_value(self):
        """Return the value today, in the instrument's own currency."""

    def return_since(self, previous_value):
        """Return the simple return, as a decimal, of today's market value over `previous_value`."""
        if previous_value <= 0:
            raise ValueError(f"the previous value must be above zero: {previous_value}")
        return (self.market_value() - previous_value) / previous_value


class Equity(Instrument):
    """Shares: a quantity and a price per share."""

    def __init__(self, name, currency, quantity, price):
        super().__init__(name, currency)
        self.quantity = quantity
        self.price = price

    def market_value(self):
        """Return quantity times price, in the share's currency."""
        return self.quantity * self.price


class Bond(Instrument):
    """A bond: face value, clean price per 100 of face, annual coupon rate and days since the last coupon."""

    def __init__(self, name, currency, face_value, clean_price, coupon_rate, days_accrued):
        super().__init__(name, currency)
        self.face_value = face_value
        self.clean_price = clean_price
        self.coupon_rate = coupon_rate
        self.days_accrued = days_accrued

    def accrued_interest(self):
        """Return the interest earned since the last coupon, in the bond's currency (actual/365)."""
        return self.face_value * self.coupon_rate * self.days_accrued / 365

    def market_value(self):
        """Return the clean value plus accrued interest, in the bond's currency."""
        return self.face_value * self.clean_price / 100 + self.accrued_interest()


class Fund(Instrument):
    """Units in a fund: a number of units and a net asset value per unit."""

    def __init__(self, name, currency, units, nav):
        super().__init__(name, currency)
        self.units = units
        self.nav = nav

    def market_value(self):
        """Return units times NAV per unit, in the fund's currency."""
        return self.units * self.nav


class Cash(Instrument):
    """A cash balance, named after its currency."""

    def __init__(self, currency, amount):
        super().__init__(f"{currency} cash", currency)
        self.amount = amount

    def market_value(self):
        """Return the balance, in its own currency."""
        return self.amount


def total_value(holdings):
    """Return the total market value of holdings that are all in one currency."""
    return sum(holding.market_value() for holding in holdings)
