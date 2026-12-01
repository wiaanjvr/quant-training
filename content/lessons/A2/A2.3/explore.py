# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.
from dataclasses import dataclass, replace
from typing import get_type_hints


def position_value(quantity: int, price: float) -> float:
    """Market value of a position, in the currency of `price`."""
    return quantity * price


@dataclass(frozen=True)
class Trade:
    """One executed trade: `quantity` shares at `price` per share, in `currency`."""

    ticker: str
    quantity: int
    price: float
    currency: str = "USD"


trade = Trade("HLX", 1_200, 41.50)

print(trade)
print("Value:", position_value(trade.quantity, trade.price))
print("Hints:", get_type_hints(position_value))
