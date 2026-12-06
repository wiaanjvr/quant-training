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

def extract_fact_sheets(payloads, max_repairs):
    if not isinstance(payloads,list) or not payloads or not isinstance(max_repairs,int) or isinstance(max_repairs,bool) or max_repairs<0:
        raise ValueError("payloads and a non-negative repair budget required")
    valid=[]; failed=[]
    for index,payload in enumerate(payloads):
        try: valid.append(validate_fact_sheet(payload))
        except ValueError as error:
            failed.append({"index":index,"error":str(error),"action":"repair" if max_repairs>0 else "human_review"})
    return {"valid":valid,"failed":failed,"attempt_budget":max_repairs}

def validate_extraction_batch(raw_records, max_repairs):
    report=extract_fact_sheets(raw_records,max_repairs)
    return {**report,"raw_record_count":len(raw_records),
            "success_rate":len(report["valid"])/len(raw_records),
            "limitations":"schema validation proves shape and constraints, not source truth"}
