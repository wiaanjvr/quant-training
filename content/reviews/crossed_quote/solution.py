from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator


class Quote(BaseModel):
    """A two-sided quote: `bid` and `ask` are prices per share."""

    ticker: str
    bid: float = Field(gt=0)
    ask: float = Field(gt=0)

    @field_validator("ticker")
    @classmethod
    def upper_case(cls, value: str) -> str:
        """Store the ticker in upper case, without surrounding spaces."""
        return value.strip().upper()

    @model_validator(mode="after")
    def not_crossed(self) -> Self:
        """A rule about two fields: the ask can never be below the bid."""
        if self.ask < self.bid:
            raise ValueError("crossed quote: ask is below bid")
        return self

    @property
    def spread_bps(self) -> float:
        """Ask minus bid as a fraction of the mid price, in basis points."""
        mid = (self.bid + self.ask) / 2
        return (self.ask - self.bid) / mid * 10_000
