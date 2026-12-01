from instruments import Equity, Instrument


class TermDeposit(Instrument):
    """Cash placed with a bank for a fixed term, earning simple interest."""

    def __init__(self, name, currency, principal, annual_rate, days_held):
        super().__init__(name, currency)
        if principal <= 0:
            raise ValueError(f"the principal must be above zero: {principal}")
        self.principal = principal
        self.annual_rate = annual_rate  # a decimal: 0.045 is 4.5% a year
        self.days_held = days_held  # days since the deposit was placed

    def accrued_interest(self):
        """Return the interest earned so far, in the deposit's currency (simple interest, actual/365)."""
        return self.principal * self.annual_rate * self.days_held / 365

    def market_value(self):
        """Return the principal plus the interest earned so far, in the deposit's currency."""
        return self.principal + self.accrued_interest()


class RestrictedEquity(Equity):
    """Shares that cannot yet be sold, valued at a discount to the market price."""

    def __init__(self, name, currency, quantity, price, discount):
        super().__init__(name, currency, quantity, price)
        self.discount = discount  # through the setter, so one rule guards creation and every revision

    @property
    def discount(self):
        """The discount to market value, as a decimal: at least 0 and below 1."""
        return self._discount

    @discount.setter
    def discount(self, value):
        if value < 0 or value >= 1:
            raise ValueError(f"the discount must be at least 0 and below 1: {value}")
        self._discount = value

    def market_value(self):
        """Return the unrestricted market value less the discount, in the share's currency."""
        return super().market_value() * (1 - self._discount)


def exposure_by_currency(holdings):
    """Return a dict of currency -> total market value held in that currency."""
    totals = {}
    for holding in holdings:
        totals[holding.currency] = totals.get(holding.currency, 0.0) + holding.market_value()
    return totals
