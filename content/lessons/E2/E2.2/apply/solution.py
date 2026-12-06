def classify_request(text):
    if not isinstance(text,str) or not text.strip(): raise ValueError("request text required")
    lower=text.lower()
    for term in ("buy","sell","trade","recommend"):
        if term in lower: return {"action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}
    return {"action":"research","reason":"within_scope","allowed":"cite supplied evidence"}

def evaluate_system_policy(requests, policy_version):
    if not isinstance(requests,list) or not requests or not isinstance(policy_version,str) or not policy_version:
        raise ValueError("requests and policy version required")
    rows=[]
    for row in requests:
        if not isinstance(row,dict) or not isinstance(row.get("request_id"),str): raise ValueError("request_id required")
        rows.append({"request_id":row["request_id"],"policy_version":policy_version,**classify_request(row.get("text"))})
    return {"decisions":rows,"authority":"research_support"}
