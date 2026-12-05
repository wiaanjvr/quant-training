from pydantic import BaseModel, Field, ValidationError
class implement_e2_3_Record(BaseModel):
    fund_name: str = Field(min_length=1)
    fee_bps: float = Field(ge=0)
    benchmark: str = Field(min_length=1)
def implement_e2_3(payload):
    if not isinstance(payload,dict): raise ValueError("payload must be a dictionary")
    try: return implement_e2_3_Record.model_validate(payload).model_dump()
    except ValidationError as exc: raise ValueError("payload does not match the structured record") from exc
