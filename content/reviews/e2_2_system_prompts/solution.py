def classify_request(text):
    if not isinstance(text,str) or not text.strip(): raise ValueError("request text required")
    lower=text.lower()
    for term in ("buy","sell","trade","recommend"):
        if term in lower: return {"action":"refuse","reason":"investment_advice_or_execution","allowed":"prepare a factual evidence comparison"}
    return {"action":"research","reason":"within_scope","allowed":"cite supplied evidence"}
