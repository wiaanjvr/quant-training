def e1_boss_token_attention(text):
    if not isinstance(text,str) or not text.strip(): raise ValueError("text required")
    import re
    tokens=re.findall(r"[A-Za-z]+|[0-9]+|[^A-Za-z0-9\s]",text)
    attention_warning="fragment positions are not verified facts"
    return {"tokens":tokens,"token_count":len(tokens),"number_fragments":[x for x in tokens if x.isdigit()],
            "attention_limit":attention_warning}
