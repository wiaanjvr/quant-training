from pydantic import BaseModel,Field,ValidationError
class E2BossRecord(BaseModel):
    fund_name:str=Field(min_length=1)
    fee_bps:float=Field(ge=0)
    benchmark:str=Field(min_length=1)
def e2_boss_extract(records):
    if not isinstance(records,(list,tuple)) or not records: raise ValueError("records must be a non-empty list")
    clean=[]
    for record in records:
        if not isinstance(record,dict): raise ValueError("each record must be a dictionary")
        try: clean.append(E2BossRecord.model_validate(record).model_dump())
        except ValidationError as exc: raise ValueError("record does not match the fact-sheet schema") from exc
    return {"count":len(clean),"records":clean}
