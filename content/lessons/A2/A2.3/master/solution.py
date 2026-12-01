from dataclasses import dataclass, field, replace
from typing import Literal


@dataclass(frozen=True)
class Trade:
    """One version of an executed trade: `quantity` whole shares at `price` per share, in `currency`."""

    trade_id: str
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: int
    price: float
    currency: str = "USD"
    version: int = 1

    def __post_init__(self) -> None:
        if self.side not in ("BUY", "SELL"):
            raise ValueError(f"side must be 'BUY' or 'SELL', got {self.side!r}")
        if self.quantity <= 0:
            raise ValueError(f"quantity must be above zero, got {self.quantity}")
        if self.price <= 0:
            raise ValueError(f"price must be above zero, got {self.price}")

    @property
    def signed_quantity(self) -> int:
        """Shares this trade adds to the position: positive for a purchase, negative for a sale."""
        if self.side == "BUY":
            return self.quantity
        return -self.quantity


@dataclass
class Blotter:
    """Every version of every trade, never overwritten. Keyed by trade id, in booking order."""

    versions: dict[str, list[Trade]] = field(default_factory=dict)

    def book(self, trade: Trade) -> None:
        """Record a new trade. Raises ValueError if its trade_id is already in the blotter."""
        if trade.trade_id in self.versions:
            raise ValueError(f"trade {trade.trade_id} is already booked: amend it instead")
        self.versions[trade.trade_id] = [trade]

    def amend(self, trade_id: str, quantity: int | None = None, price: float | None = None) -> Trade:
        """Record and return the next version of a trade, changing only the values supplied."""
        latest = self.versions[trade_id][-1]
        new_quantity = latest.quantity
        if quantity is not None:
            new_quantity = quantity
        new_price = latest.price
        if price is not None:
            new_price = price
        # replace() runs __post_init__, so an impossible amendment fails here, before anything is stored.
        amended = replace(latest, quantity=new_quantity, price=new_price, version=latest.version + 1)
        self.versions[trade_id].append(amended)
        return amended

    def history(self, trade_id: str) -> list[Trade]:
        """Every version of a trade, oldest first, as a new list."""
        return list(self.versions[trade_id])

    def current(self) -> list[Trade]:
        """The latest version of every trade, in the order the trades were first booked."""
        return [versions[-1] for versions in self.versions.values()]

    def position(self, ticker: str) -> int:
        """Net shares of `ticker` across the current trades: purchases minus sales."""
        return sum(trade.signed_quantity for trade in self.current() if trade.ticker == ticker)
