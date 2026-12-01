# Explore: change values, run, look at the output and the Variables panel.
# Nothing here is graded.
from pydantic import BaseModel, Field, ValidationError, field_validator


class Position(BaseModel):
    """One row of a position feed."""

    ticker: str
    quantity: int = Field(gt=0)
    price: float = Field(gt=0)
    currency: str = "USD"


# A row as a CSV reader delivers it: every value is text.
row = {"ticker": "HLX", "quantity": "250", "price": "41.50"}
position = Position.model_validate(row)

print(position)
print(type(position.quantity).__name__, type(position.price).__name__)
print(position.model_dump())
