class Position:
    """A holding of one security: a quantity that changes only by trading, and a price that is never negative."""

    def __init__(self, ticker, quantity, price):
        if quantity < 0:
            raise ValueError(f"quantity cannot be negative: {quantity}")
        self.ticker = ticker
        self._quantity = quantity
        self.price = price  # assigned through the property, so the setter checks the first price too
        self.trades = []  # created here, so every position has its own list

    @property
    def quantity(self):
        """Units held. Read-only: it changes only through buy() and sell()."""
        return self._quantity

    @property
    def price(self):
        """Price per unit, in the security's currency. Never negative."""
        return self._price

    @price.setter
    def price(self, value):
        if value < 0:
            raise ValueError(f"price cannot be negative: {value}")
        self._price = value

    @property
    def market_value(self):
        """Quantity times the current price, in the security's currency."""
        return self._quantity * self._price

    def buy(self, size):
        """Add `size` units to the holding and record the trade."""
        if size <= 0:
            raise ValueError(f"the size of a trade must be above zero: {size}")
        self._quantity += size
        self.trades.append(size)

    def sell(self, size):
        """Remove `size` units from the holding and record the trade. Cannot exceed the quantity held."""
        if size <= 0:
            raise ValueError(f"the size of a trade must be above zero: {size}")
        if size > self._quantity:
            raise ValueError(f"cannot sell {size} of {self.ticker}: only {self._quantity} held")
        self._quantity -= size
        self.trades.append(-size)

    def __eq__(self, other):
        if not isinstance(other, Position):
            return NotImplemented
        return (self.ticker, self.quantity, self.price) == (other.ticker, other.quantity, other.price)

    def __repr__(self):
        return f"Position({self.ticker!r}, {self.quantity!r}, {self.price!r})"
