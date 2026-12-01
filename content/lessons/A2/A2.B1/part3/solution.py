"""The instrument library, part 3: the audit trail and the statement.

Units, stated once so that nobody has to ask:
  * a quantity is a number of shares, an amount of nominal, a cash balance or a number of fund units;
  * a unit value is what ONE unit of quantity is worth, in the instrument's own currency;
  * bond prices are quoted per 100 of nominal, and rates are decimals (0.0425 is 4.25%);
  * an exchange rate is the number of base-currency units that one unit of a currency buys.
"""

import functools
import json
import time
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, TextIO

from pydantic import BaseModel, StringConstraints

CURRENCIES = frozenset({"USD", "GBP", "EUR", "ZAR"})
PRICE_BASIS = 100.0  # bond prices are quoted per 100 of nominal
DAYS_IN_YEAR = 365  # the house accrual convention: actual/365


def require(condition: bool, message: str) -> None:
    """Raise ValueError with `message` unless `condition` holds."""
    if not condition:
        raise ValueError(message)


def require_identity(identifier: str, currency: str) -> None:
    """Every instrument needs a name and one of the firm's four currencies."""
    require(identifier != "", "identifier must not be empty")
    require(currency in CURRENCIES, f"unknown currency {currency!r}: expected one of {sorted(CURRENCIES)}")


# ---- The interface ------------------------------------------------------------------------


class Instrument(ABC):
    """Anything a client can hold. A subclass says what it is and what one unit of it is worth."""

    identifier: str
    currency: str

    @property
    @abstractmethod
    def asset_class(self) -> str:
        """The reporting bucket, such as 'equity', 'bond', 'cash' or 'fund'."""

    @property
    @abstractmethod
    def unit_value(self) -> float:
        """Value of one unit of quantity, in the instrument's own currency."""


# ---- The instruments ----------------------------------------------------------------------
# Frozen dataclasses: a price on a valuation date is a fact, and facts are superseded, not edited.


@dataclass(frozen=True)
class Equity(Instrument):
    """A listed share. One unit is one share."""

    identifier: str
    currency: str
    price: float  # last price of one share, in `currency`

    def __post_init__(self) -> None:
        require_identity(self.identifier, self.currency)
        require(self.price > 0, f"price must be positive, got {self.price}")

    @property
    def asset_class(self) -> str:
        """Shares report under 'equity'."""
        return "equity"

    @property
    def unit_value(self) -> float:
        """Value of one share: its price."""
        return self.price


@dataclass(frozen=True)
class Bond(Instrument):
    """A fixed-coupon bond. One unit is 1 of nominal (face value)."""

    identifier: str
    currency: str
    clean_price: float  # quoted price per 100 nominal, excluding accrued interest
    coupon_rate: float  # annual coupon, as a decimal fraction of nominal
    days_accrued: int  # days since the last coupon was paid

    def __post_init__(self) -> None:
        require_identity(self.identifier, self.currency)
        require(self.clean_price > 0, f"clean_price must be positive, got {self.clean_price}")
        require(self.coupon_rate >= 0, f"coupon_rate cannot be negative, got {self.coupon_rate}")
        require(self.days_accrued >= 0, f"days_accrued cannot be negative, got {self.days_accrued}")

    @property
    def asset_class(self) -> str:
        """Bonds report under 'bond'."""
        return "bond"

    @property
    def accrued_interest(self) -> float:
        """Interest earned since the last coupon, per 100 nominal (actual/365)."""
        return PRICE_BASIS * self.coupon_rate * self.days_accrued / DAYS_IN_YEAR

    @property
    def dirty_price(self) -> float:
        """What a buyer actually pays per 100 nominal: the clean price plus accrued interest."""
        return self.clean_price + self.accrued_interest

    @property
    def unit_value(self) -> float:
        """Value of 1 nominal: the dirty price, rescaled from per-100 to per-1."""
        return self.dirty_price / PRICE_BASIS


@dataclass(frozen=True)
class Cash(Instrument):
    """A cash balance. One unit is one unit of the currency."""

    currency: str

    def __post_init__(self) -> None:
        require(self.currency in CURRENCIES, f"unknown currency {self.currency!r}")

    @property
    def identifier(self) -> str:
        """Cash is named after its currency: 'CASH.USD'."""
        return f"CASH.{self.currency}"

    @property
    def asset_class(self) -> str:
        """Cash reports under 'cash'."""
        return "cash"

    @property
    def unit_value(self) -> float:
        """One unit of a currency is worth exactly one unit of that currency."""
        return 1.0


@dataclass(frozen=True)
class Position:
    """A holding: how much of one instrument. It never asks what kind of instrument it has."""

    instrument: Instrument
    quantity: float

    def __post_init__(self) -> None:
        overdraft_allowed = self.instrument.asset_class == "cash"
        require(
            overdraft_allowed or self.quantity > 0,
            f"quantity of {self.instrument.identifier} must be positive, got {self.quantity}",
        )

    @property
    def currency(self) -> str:
        """The currency this position is valued in: its instrument's."""
        return self.instrument.currency

    @property
    def market_value(self) -> float:
        """Quantity times unit value, in the instrument's own currency."""
        return self.quantity * self.instrument.unit_value


@dataclass(frozen=True)
class Fund(Instrument):
    """A fund. One unit is one fund unit, worth its share of what the fund holds.

    Composition, not inheritance: a fund IS an instrument and HAS holdings.
    """

    identifier: str
    currency: str
    units_in_issue: float
    holdings: tuple[Position, ...]

    def __post_init__(self) -> None:
        # A frozen dataclass forbids ordinary assignment, even here. object.__setattr__ is the
        # sanctioned way to normalise a field while the object is still being built. Taking a
        # tuple copy means the caller's list can change afterwards without changing the fund.
        object.__setattr__(self, "holdings", tuple(self.holdings))
        require_identity(self.identifier, self.currency)
        require(self.units_in_issue > 0, f"units_in_issue must be positive, got {self.units_in_issue}")
        for holding in self.holdings:
            require(
                holding.currency == self.currency,
                f"{self.identifier} is a {self.currency} fund and cannot add up a holding in {holding.currency}",
            )

    @property
    def asset_class(self) -> str:
        """Funds report under 'fund'."""
        return "fund"

    @property
    def net_asset_value(self) -> float:
        """Total market value of what the fund holds, in the fund's currency."""
        return sum(holding.market_value for holding in self.holdings)

    @property
    def unit_value(self) -> float:
        """Net asset value per unit in issue."""
        return self.net_asset_value / self.units_in_issue


# ---- The boundary -------------------------------------------------------------------------
# Pydantic models describe the SHAPE of what the custodian sends and clean its text. The value
# rules (a price is positive, a fund has one currency) live in the constructors above, once.

Code = Annotated[str, StringConstraints(strip_whitespace=True, to_upper=True)]


class HoldingRecord(BaseModel):
    """What every custodian record carries."""

    currency: Code
    quantity: float

    def to_position(self) -> Position:
        """Build the validated holding this record describes."""
        raise NotImplementedError


class EquityRecord(HoldingRecord):
    """An equity holding: `quantity` is a number of shares."""

    identifier: Code
    price: float

    def to_position(self) -> Position:
        """Build the equity position."""
        return Position(Equity(self.identifier, self.currency, self.price), self.quantity)


class BondRecord(HoldingRecord):
    """A bond holding: `quantity` is the nominal held."""

    identifier: Code
    clean_price: float
    coupon_rate: float
    days_accrued: int

    def to_position(self) -> Position:
        """Build the bond position."""
        bond = Bond(self.identifier, self.currency, self.clean_price, self.coupon_rate, self.days_accrued)
        return Position(bond, self.quantity)


class CashRecord(HoldingRecord):
    """A cash balance: `quantity` is the balance, which may be negative."""

    def to_position(self) -> Position:
        """Build the cash position."""
        return Position(Cash(self.currency), self.quantity)


class FundRecord(HoldingRecord):
    """A fund holding: `quantity` is the number of units held; `holdings` are records themselves."""

    identifier: Code
    units_in_issue: float
    holdings: list[dict[str, Any]]

    def to_position(self) -> Position:
        """Build the fund from its own holdings, then the position in it."""
        holdings = tuple(position_from_record(holding) for holding in self.holdings)
        return Position(Fund(self.identifier, self.currency, self.units_in_issue, holdings), self.quantity)


RECORD_MODELS: dict[str, type[HoldingRecord]] = {
    "equity": EquityRecord,
    "bond": BondRecord,
    "cash": CashRecord,
    "fund": FundRecord,
}


def position_from_record(record: dict[str, Any]) -> Position:
    """Turn one raw custodian record into a validated Position, or raise ValueError saying why."""
    if not isinstance(record, dict):
        raise ValueError(f"a holding record must be a mapping of field names to values, got {record!r}")
    kind = str(record.get("kind", "")).strip().lower()
    if kind not in RECORD_MODELS:
        raise ValueError(f"unknown kind of holding: {record.get('kind')!r}")
    return RECORD_MODELS[kind].model_validate(record).to_position()

# ---- Part 2: the portfolio ----------------------------------------------------------------


def to_base(amount: float, currency: str, base_currency: str, rates: dict[str, float]) -> float:
    """Convert `amount` of `currency` into the base currency.

    `rates[code]` is the number of base-currency units that one unit of `code` buys. The base
    currency is worth exactly one of itself and needs no entry. A missing rate is an error: a
    valuation that guesses is worse than no valuation.
    """
    if currency == base_currency:
        return amount
    if currency not in rates:
        raise KeyError(f"no {currency} rate supplied for a valuation in {base_currency}")
    return amount * rates[currency]


def expand(position: Position) -> Iterator[Position]:
    """Yield `position` itself or, for a fund, the holder's share of each thing the fund holds.

    Looking through is the one question only a fund can answer, so this is the one place the
    library asks whether an instrument is a fund. Funds inside funds are expanded in turn.
    """
    instrument = position.instrument
    if not isinstance(instrument, Fund):
        yield position
        return
    share = position.quantity / instrument.units_in_issue
    for holding in instrument.holdings:
        yield from expand(Position(holding.instrument, holding.quantity * share))


GROUPINGS: dict[str, Callable[[Position], str]] = {
    "asset_class": lambda position: position.instrument.asset_class,
    "currency": lambda position: position.currency,
}


class Portfolio:
    """A client's positions, valued in one base currency."""

    def __init__(self, name: str, base_currency: str, positions: Iterable[Position] = ()) -> None:
        require(base_currency in CURRENCIES, f"unknown base currency {base_currency!r}")
        self.name = name
        self.base_currency = base_currency
        # Our own list, made once: the caller's iterable may be a generator, and may change later.
        self._positions = list(positions)

    def add(self, position: Position) -> None:
        """Add one position to the portfolio."""
        self._positions.append(position)

    def __len__(self) -> int:
        return len(self._positions)

    def __iter__(self) -> Iterator[Position]:
        return iter(self._positions)

    def look_through(self) -> Iterator[Position]:
        """Stream the positions with every fund replaced by the client's share of its holdings."""
        for position in self._positions:
            yield from expand(position)

    def value_of(self, position: Position, rates: dict[str, float]) -> float:
        """Market value of one position, in the base currency."""
        return to_base(position.market_value, position.currency, self.base_currency, rates)

    def value(self, rates: dict[str, float]) -> float:
        """Total market value of the portfolio, in the base currency."""
        return sum((self.value_of(position, rates) for position in self._positions), 0.0)

    def exposure(
        self, rates: dict[str, float], by: str = "asset_class", look_through: bool = False
    ) -> dict[str, float]:
        """Base-currency value per asset class, or per currency, of the positions."""
        require(by in GROUPINGS, f"exposure is reported by {sorted(GROUPINGS)}, not by {by!r}")
        positions = self.look_through() if look_through else self._positions
        totals: dict[str, float] = {}
        for position in positions:
            group = GROUPINGS[by](position)
            totals[group] = totals.get(group, 0.0) + self.value_of(position, rates)
        return totals

    def weights(self, rates: dict[str, float]) -> dict[str, float]:
        """Each identifier's share of the portfolio's value, as a decimal. The weights sum to one."""
        total = self.value(rates)  # worked out once, not once per position
        require(total != 0, f"{self.name} is worth nothing, so its weights are undefined")
        values: dict[str, float] = {}
        for position in self._positions:
            identifier = position.instrument.identifier
            values[identifier] = values.get(identifier, 0.0) + self.value_of(position, rates)
        return {identifier: value / total for identifier, value in values.items()}


def stream_positions(path: str | Path) -> Iterator[Position]:
    """Yield one validated Position per record of a JSON Lines file, reading a line at a time.

    The file is never held in memory whole, and it is closed when the stream ends or is abandoned.
    A record that cannot be trusted raises ValueError naming its line, when the stream reaches it.
    """
    with open(path, encoding="utf-8") as lines:
        for number, line in enumerate(lines, start=1):
            if line.strip() == "":
                continue
            try:
                position = position_from_record(json.loads(line))
            except ValueError as error:
                raise ValueError(f"line {number}: {error}") from error
            yield position

# ---- Part 3: the audit trail and the statement --------------------------------------------

open_trails: list[TextIO] = []  # audit trails currently open; the innermost is last


@contextmanager
def audit_trail(path: str | Path) -> Iterator[TextIO]:
    """Open an audit trail: while the block runs, audited calls are appended to the file at `path`.

    The file is opened for appending, because an audit trail is never overwritten. When the block
    ends, however it ends, the trail is retired and the file is closed.
    """
    with open(path, "a", encoding="utf-8") as trail:
        open_trails.append(trail)
        try:
            yield trail
        finally:
            open_trails.pop()


def record_call(function_name: str, error: str | None, seconds: float) -> None:
    """Append one entry to the innermost open trail and push it to disk at once."""
    entry = {
        "function": function_name,
        "status": "ok" if error is None else "error",
        "error": error,
        "seconds": seconds,
    }
    trail = open_trails[-1]
    trail.write(json.dumps(entry) + "\n")
    trail.flush()  # an entry still in a buffer when the process dies was never recorded


def audited(function: Callable[..., Any]) -> Callable[..., Any]:
    """Decorate `function` so that every call made while an audit trail is open is recorded."""

    @functools.wraps(function)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        """Call the function unchanged; record what ran, how it ended and how long it took."""
        if not open_trails:
            return function(*args, **kwargs)
        started = time.perf_counter()
        error = None
        try:
            return function(*args, **kwargs)
        except Exception as raised:
            error = type(raised).__name__
            raise
        finally:
            record_call(function.__name__, error, time.perf_counter() - started)

    return wrapper


def statement_row(label: str, value: float, weight: float) -> str:
    """One aligned line: a label, a base-currency value, and a weight shown as a percentage."""
    return f"{label:<10}{value:>16,.2f}{weight:>9.1%}"


@audited
def statement(portfolio: Portfolio, rates: dict[str, float], previous_value: float | None = None) -> str:
    """The valuation statement every desk sends: value and weight by asset class, in base currency.

    `previous_value` is the portfolio's value at the last valuation, in base currency. The change
    shown is a simple return on value. It is not investment performance: money paid in or taken out
    moves it too.
    """
    total = portfolio.value(rates)
    require(total != 0, f"{portfolio.name} is worth nothing: there is nothing to state")
    exposure = portfolio.exposure(rates, by="asset_class")
    lines = [f"{portfolio.name}: valuation in {portfolio.base_currency}"]
    for asset_class in sorted(exposure):
        lines.append(statement_row(asset_class, exposure[asset_class], exposure[asset_class] / total))
    lines.append(statement_row("total", total, 1.0))
    if previous_value is not None:
        require(previous_value > 0, f"previous_value must be positive, got {previous_value}")
        change = total / previous_value - 1
        lines.append(f"change since previous valuation: {change:+.2%}")
    return "\n".join(lines)

# ---- Trying it ----------------------------------------------------------------------------

RATES = {"GBP": 1.27, "EUR": 1.08, "ZAR": 0.055}  # US dollars per one unit of each currency

okafor = Portfolio("Okafor Family Trust", "USD", stream_positions("okafor_positions.jsonl"))
with audit_trail("month_end_audit.jsonl"):
    print(statement(okafor, RATES, previous_value=2_780_000.00))
with open("month_end_audit.jsonl", encoding="utf-8") as trail_file:
    print(trail_file.read())
