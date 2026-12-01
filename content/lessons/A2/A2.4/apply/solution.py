from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator


class Confirmation(BaseModel):
    """A broker's confirmation of one trade. `price` is per share and `fees` a total, both in `currency`."""

    trade_id: str
    ticker: str
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    fees: float = Field(default=0.0, ge=0)
    currency: Literal["USD", "GBP", "EUR", "ZAR"]
    trade_date: date
    settle_date: date

    @field_validator("ticker", "side", mode="before")
    @classmethod
    def tidy_code(cls, value):
        """Strip spaces and upper-case text. Anything else is left for the type check to refuse."""
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="after")
    def settles_after_trading(self) -> Self:
        """A rule about two fields: a trade cannot settle before it is traded."""
        if self.settle_date < self.trade_date:
            raise ValueError("settle_date is before trade_date")
        return self

    @property
    def net_amount(self) -> float:
        """Cash that changes hands, in `currency`: cost of a purchase, or proceeds of a sale."""
        gross = self.quantity * self.price
        if self.side == "BUY":
            return gross + self.fees
        return gross - self.fees


def problems(json_text: str) -> list[str]:
    """Every fault in one confirmation as 'field: message' strings. An empty list means it is sound."""
    try:
        Confirmation.model_validate_json(json_text)
    except ValidationError as error:
        found = []
        for fault in error.errors():
            field_name = "confirmation"
            if fault["loc"]:
                field_name = str(fault["loc"][0])
            found.append(f"{field_name}: {fault['msg']}")
        return found
    return []


def ledger_row(confirmation: Confirmation) -> dict:
    """The confirmation as a dict that json.dumps accepts (dates as text), with its net amount."""
    row = confirmation.model_dump(mode="json")
    row["net_amount"] = confirmation.net_amount
    return row
