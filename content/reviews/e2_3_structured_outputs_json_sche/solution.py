def validate_fact_sheet(payload):
    if not isinstance(payload,dict): raise ValueError("JSON object required")
    required={"fund_id","fee_bps","currency"}
    if not required<=set(payload): raise ValueError("required fields missing")
    if set(payload)!=required: raise ValueError("unknown field")
    if not isinstance(payload["fund_id"],str) or not payload["fund_id"].strip(): raise ValueError("fund_id required")
    fee=payload["fee_bps"]
    if not isinstance(fee,int) or isinstance(fee,bool) or not 0<=fee<=1000: raise ValueError("fee_bps must be 0..1000 bps")
    if payload["currency"] not in {"USD","GBP","EUR","ZAR"}: raise ValueError("unsupported currency")
    return {"fund_id":payload["fund_id"],"fee_bps":fee,"currency":payload["currency"],"validated":True}
