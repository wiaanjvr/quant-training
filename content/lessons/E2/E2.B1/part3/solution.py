def e2_boss_extract_fact(payload):
    if not isinstance(payload,dict): raise ValueError("record required")
    required={"fund_id","fee_bps","currency","benchmark"}
    if set(payload)!=required: raise ValueError("exact contract required")
    if not isinstance(payload["fund_id"],str) or not payload["fund_id"]: raise ValueError("fund ID required")
    if not isinstance(payload["fee_bps"],int) or isinstance(payload["fee_bps"],bool) or not 0<=payload["fee_bps"]<=1000: raise ValueError("fee bps range")
    if payload["currency"] not in {"USD","GBP","EUR","ZAR"}: raise ValueError("currency")
    if not isinstance(payload["benchmark"],str) or not payload["benchmark"]: raise ValueError("benchmark")
    return {**payload,"source_checked":False,"validated":True}

def e2_boss_service(payload, model_quality, maximum_usd):
    record=e2_boss_extract_fact(payload)
    if not isinstance(model_quality,(int,float)) or isinstance(model_quality,bool) or not 0<=model_quality<=1 or not isinstance(maximum_usd,(int,float)) or isinstance(maximum_usd,bool) or maximum_usd<0: raise ValueError("quality and budget required")
    cost=(1200*2+180*6)/1_000_000
    return {"record":record,"route":"compact" if model_quality>=0.9 else "balanced",
            "approved":cost<=maximum_usd,"cost_usd":cost,"human_owner":"Camille's team",
            "limitations":"schema pass and a held-out score do not prove every future source or client use"}
