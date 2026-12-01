from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class CustodianPosition(BaseModel):
    """One validated row of the custodian's position feed."""

    account: str = Field(min_length=1)
    ticker: str = Field(min_length=1)
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    currency: Literal["USD", "GBP", "EUR", "ZAR"]
    as_of: date

    @field_validator("ticker", "currency", mode="before")
    @classmethod
    def tidy_code(cls, value):
        """Strip spaces and upper-case text. Anything else is left for the type check to refuse."""
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("as_of", mode="before")
    @classmethod
    def day_first_date(cls, value):
        """Rewrite 13/03/2026 (day first) as 2026-03-13, which Pydantic then parses and checks."""
        if isinstance(value, str) and "/" in value:
            day, month, year = value.strip().split("/")
            return f"{year}-{month}-{day}"
        return value

    @property
    def market_value(self) -> float:
        """Quantity times price, in the position's currency."""
        return self.quantity * self.price


def value_by_currency(positions: list[CustodianPosition]) -> dict[str, float]:
    """Total market value per currency, for positions that have already been validated."""
    totals: dict[str, float] = {}
    for position in positions:
        totals[position.currency] = totals.get(position.currency, 0.0) + position.market_value
    return totals
