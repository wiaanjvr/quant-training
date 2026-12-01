from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class CustodianPosition(BaseModel):
    """One validated row of the custodian's position feed."""

    ...


def value_by_currency(positions: list[CustodianPosition]) -> dict[str, float]:
    """Total market value per currency, for positions that have already been validated."""
    ...


# Scratch area: Dev's three rows, as a CSV reader delivers them. Run executes this file.
rows = [
    {"account": "VH-1042", "ticker": "HLX", "quantity": "250", "price": "41.50", "currency": "USD", "as_of": "2026-03-13"},
    {"account": "VH-1042", "ticker": " orb ", "quantity": "-4000", "price": "18.20", "currency": "usd", "as_of": "13/03/2026"},
    {"account": "VH-2210", "ticker": "KDR", "quantity": "1200", "price": "n/a", "currency": "zar ", "as_of": "2026-03-13"},
]
