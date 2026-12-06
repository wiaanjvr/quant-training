def e2_boss_extract_fact(payload):
    if not isinstance(payload,dict): raise ValueError("record required")
    required={"fund_id","fee_bps","currency","benchmark"}
    if set(payload)!=required: raise ValueError("exact contract required")
    if not isinstance(payload["fund_id"],str) or not payload["fund_id"]: raise ValueError("fund ID required")
    if not isinstance(payload["fee_bps"],int) or isinstance(payload["fee_bps"],bool) or not 0<=payload["fee_bps"]<=1000: raise ValueError("fee bps range")
    if payload["currency"] not in {"USD","GBP","EUR","ZAR"}: raise ValueError("currency")
    if not isinstance(payload["benchmark"],str) or not payload["benchmark"]: raise ValueError("benchmark")
    return {**payload,"source_checked":False,"validated":True}
