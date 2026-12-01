import json
from dataclasses import dataclass
from datetime import date
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator


class CashInstruction(BaseModel):
    """One instruction to move a client's cash. `amount` is in units of `currency`."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    instruction_id: str = Field(min_length=1)
    client: str
    kind: Literal["DEPOSIT", "WITHDRAWAL"]
    amount: float = Field(gt=0, strict=True)
    currency: Literal["USD", "GBP", "EUR", "ZAR"]
    value_date: date
    requested_by: str
    approved_by: str | None = None

    @field_validator("kind", "currency", mode="before")
    @classmethod
    def tidy_code(cls, value):
        """Strip spaces and upper-case text. Anything else is left for the type check to refuse."""
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="after")
    def second_pair_of_eyes(self) -> Self:
        """A withdrawal must be approved, and not by the person who requested it."""
        if self.kind == "WITHDRAWAL":
            if not self.approved_by:
                raise ValueError("a withdrawal must be approved")
            if self.approved_by == self.requested_by:
                raise ValueError("a withdrawal cannot be approved by the person who requested it")
        return self


@dataclass(frozen=True)
class Reject:
    """One reason a row was refused. Built by our own code, so a plain record is enough."""

    row: int
    field_name: str
    reason: str


def intake(json_text: str) -> tuple[list[CashInstruction], list[Reject]]:
    """Validate a JSON array of instructions. Returns the accepted instructions and every reject."""
    rows = json.loads(json_text)
    if not isinstance(rows, list):
        raise ValueError("an instruction file must be a JSON array")
    accepted: list[CashInstruction] = []
    rejects: list[Reject] = []
    seen: set[str] = set()
    for number, row in enumerate(rows, start=1):
        try:
            instruction = CashInstruction.model_validate(row)
        except ValidationError as error:
            for fault in error.errors():
                field_name = "instruction"
                if fault["loc"]:
                    field_name = str(fault["loc"][0])
                rejects.append(Reject(number, field_name, fault["msg"]))
            continue
        if instruction.instruction_id in seen:
            rejects.append(Reject(number, "instruction_id", "duplicate of an instruction already accepted"))
            continue
        seen.add(instruction.instruction_id)
        accepted.append(instruction)
    return accepted, rejects


def net_cash(instructions: list[CashInstruction]) -> dict[str, float]:
    """Net cash per currency: deposits minus withdrawals. Trusts its input, which is already validated."""
    totals: dict[str, float] = {}
    for instruction in instructions:
        signed = instruction.amount
        if instruction.kind == "WITHDRAWAL":
            signed = -instruction.amount
        totals[instruction.currency] = totals.get(instruction.currency, 0.0) + signed
    return totals
