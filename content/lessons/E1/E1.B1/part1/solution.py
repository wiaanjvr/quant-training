import re
def e1_boss_mini_model(texts,seed):
    if not isinstance(texts,(list,tuple)) or not texts: raise ValueError("texts must be a non-empty list")
    if isinstance(seed,bool) or not isinstance(seed,int) or seed<=0: raise ValueError("seed must be a positive integer")
    total=0
    for text in texts:
        if not isinstance(text,str) or not text: raise ValueError("each text must be a non-empty string")
        total+=len(re.findall(r"\S+",text))
    return {"count":len(texts),"total_fragments":total,"seed":seed}
