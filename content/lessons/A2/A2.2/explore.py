# Explore: add classes, run, and look at the output and the Variables panel.
# Nothing here is graded.
from abc import ABC, abstractmethod


class Instrument(ABC):
    """Anything a client can hold. Subclasses say how it is valued."""

    def __init__(self, name, currency):
        self.name = name
        self.currency = currency

    @abstractmethod
    def market_value(self):
        """Return the value today, in the instrument's own currency."""


class Equity(Instrument):
    def __init__(self, name, currency, quantity, price):
        super().__init__(name, currency)
        self.quantity = quantity
        self.price = price

    def market_value(self):
        return self.quantity * self.price


class Bond(Instrument):
    def __init__(self, name, currency, face_value, clean_price, coupon_rate, days_accrued):
        super().__init__(name, currency)
        self.face_value = face_value
        self.clean_price = clean_price        # per 100 of face value
        self.coupon_rate = coupon_rate        # annual, as a decimal
        self.days_accrued = days_accrued      # days since the last coupon

    def market_value(self):
        accrued = self.face_value * self.coupon_rate * self.days_accrued / 365
        return self.face_value * self.clean_price / 100 + accrued


class Cash(Instrument):
    def __init__(self, currency, amount):
        super().__init__(f"{currency} cash", currency)
        self.amount = amount

    def market_value(self):
        return self.amount


holdings = [
    Equity("Helix Therapeutics", "GBP", 1_500, 84.20),
    Bond("Garrowby Bank 4% 2031", "GBP", 200_000, 98.50, 0.04, 73),
    Cash("GBP", 40_000.0),
]

# The whole valuation. It never asks what kind of thing it is holding.
for holding in holdings:
    print(f"{holding.name:<24}{holding.market_value():>14,.2f} {holding.currency}")

total = sum(holding.market_value() for holding in holdings)
print(f"{'Total':<24}{total:>14,.2f} GBP")
