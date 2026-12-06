from pydantic import BaseModel, Field, ValidationError
class Fact(BaseModel, extra="forbid"):
    fund_id: str = Field(min_length=1)
    fee_bps: int = Field(ge=0, le=1000)

try:
    record = Fact(fund_id="", fee_bps=-2)
except ValidationError as error:
    print(error.error_count())
