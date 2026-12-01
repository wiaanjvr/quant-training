class Position:
    """One line of a book: a ticker, the units held and the price per unit, in the book's currency."""

    def __init__(self, ticker, quantity, price):
        if quantity <= 0:
            raise ValueError(f"quantity must be above zero: {quantity}")
        self.ticker = ticker
        self.quantity = quantity
        self.price = price  # through the setter, so one rule guards creation and every later update

    @property
    def price(self):
        """Price per unit, in the book's currency. Never negative."""
        return self._price

    @price.setter
    def price(self, value):
        if value < 0:
            raise ValueError(f"price cannot be negative: {value}")
        self._price = value

    @property
    def market_value(self):
        """Quantity times the current price, in the book's currency."""
        return self.quantity * self._price

    def __eq__(self, other):
        if not isinstance(other, Position):
            return NotImplemented
        return (self.ticker, self.quantity, self.price) == (other.ticker, other.quantity, other.price)

    def __lt__(self, other):
        if not isinstance(other, Position):
            return NotImplemented
        return self.market_value < other.market_value

    def __repr__(self):
        return f"Position({self.ticker!r}, {self.quantity!r}, {self.price!r})"


class Book:
    """One client's positions: at most one per ticker."""

    def __init__(self, client):
        self.client = client
        self._positions = {}  # ticker -> Position, created here so that no two books share it

    def add(self, position):
        """Add a position. A ticker the book already holds is refused."""
        if position.ticker in self._positions:
            raise ValueError(f"{self.client} already holds {position.ticker}")
        self._positions[position.ticker] = position

    def positions(self):
        """Return a new list of the positions, largest market value first."""
        return sorted(self._positions.values(), reverse=True)

    def value(self):
        """Return the total market value of the book, in the book's currency."""
        return sum(position.market_value for position in self._positions.values())

    def weights(self):
        """Return a dict of ticker -> share of the book's value, as decimals. Empty if the book is worth nothing."""
        total = self.value()
        if total == 0:
            return {}
        return {ticker: position.market_value / total for ticker, position in self._positions.items()}

    def reprice(self, prices):
        """Apply new prices from a dict of ticker -> price. Either every price meant for this book is applied, or none."""
        previous = {ticker: self._positions[ticker].price for ticker in prices if ticker in self._positions}
        try:
            for ticker in previous:
                self._positions[ticker].price = prices[ticker]
        except ValueError:
            for ticker, old_price in previous.items():
                self._positions[ticker].price = old_price
            raise  # the same error, once the book is back as it was

    def __eq__(self, other):
        if not isinstance(other, Book):
            return NotImplemented
        return self.client == other.client and self._positions == other._positions

    def __repr__(self):
        return f"Book({self.client!r}, positions={len(self._positions)})"
