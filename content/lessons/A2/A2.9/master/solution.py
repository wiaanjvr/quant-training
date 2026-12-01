from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Position:
    """One holding: client, ticker, quantity and price. Immutable, so it is safe to share between scenarios."""

    client: str
    ticker: str
    quantity: float
    price: float

    def market_value(self):
        """Quantity times price, in the currency of the price."""
        return self.quantity * self.price


def reprice(book, new_prices):
    """A scenario: a new list that shares every untouched position and holds a new one where a price changed."""
    return [
        Position(position.client, position.ticker, position.quantity, new_prices[position.ticker])
        if position.ticker in new_prices
        else position
        for position in book
    ]


def book_value(book):
    """Total market value of a list of positions."""
    return sum(position.market_value() for position in book)


def worst_scenario(book, shocks):
    """(name, value) of the scenario with the lowest book value, the first on a tie; None if there are no shocks."""
    worst = None
    for name, new_prices in shocks.items():
        value = book_value(reprice(book, new_prices))
        if worst is None or value < worst[1]:
            worst = (name, value)
    return worst
