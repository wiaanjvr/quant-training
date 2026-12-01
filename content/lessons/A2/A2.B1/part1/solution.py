"""The instrument library, part 1: instruments, positions and validated custodian records.

Units, stated once so that nobody has to ask:
  * a quantity is a number of shares, an amount of nominal, a cash balance or a number of fund units;
  * a unit value is what ONE unit of quantity is worth, in the instrument's own currency;
  * bond prices are quoted per 100 of nominal, and rates are decimals (0.0425 is 4.25%).
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Annotated, Any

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


# ---- Trying it ----------------------------------------------------------------------------

bond_position = position_from_record(
    {"kind": "bond", "identifier": " ald-4.25-2031 ", "currency": "gbp", "clean_price": "98.75",
     "coupon_rate": 0.0425, "days_accrued": 73, "quantity": 400_000}
)
bond = bond_position.instrument
print(bond)
print("accrued", bond.accrued_interest, "| dirty", bond.dirty_price, "| per 100 of nominal")
print("market value", bond_position.market_value, bond_position.currency)
