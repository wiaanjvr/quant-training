class Security:
    """A security the firm can hold: its ticker, its name and the currency it is priced in."""

    CURRENCIES = ("USD", "GBP", "EUR", "ZAR")

    def __init__(self, ticker, name, currency):
        if currency not in self.CURRENCIES:
            raise ValueError(f"unknown currency {currency!r}: the firm deals in {', '.join(self.CURRENCIES)}")
        self.ticker = ticker
        self.name = name
        self.currency = currency

    def __repr__(self):
        return f"Security({self.ticker!r}, {self.name!r}, {self.currency!r})"


class Position:
    """A holding of one security: the units held and the price per unit."""

    def __init__(self, security, quantity, price):
        if quantity < 0:
            raise ValueError(f"quantity cannot be negative: {quantity}")
        if price < 0:
            raise ValueError(f"price cannot be negative: {price}")
        self.security = security
        self.quantity = quantity
        self.price = price

    def market_value(self):
        """Return quantity times price, in the security's currency."""
        return self.quantity * self.price

    def __repr__(self):
        return f"Position({self.security!r}, {self.quantity!r}, {self.price!r})"


def position_from_row(row):
    """Return the Position described by one row (a dict) of Dev's old holdings book."""
    security = Security(row["ticker"], row["name"], row["currency"])
    return Position(security, row["quantity"], row["price"])
