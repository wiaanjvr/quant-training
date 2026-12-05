import math
def implement_e1_4(left,right):
    if not isinstance(left,(list,tuple)) or not isinstance(right,(list,tuple)) or not left or len(left)!=len(right): raise ValueError("paired vectors required")
    dot=ln=rn=0.0
    for a,b in zip(left,right):
        if not isinstance(a,(int,float)) or not isinstance(b,(int,float)): raise ValueError("numeric vectors required")
        dot+=float(a)*float(b); ln+=float(a)*float(a); rn+=float(b)*float(b)
    if ln==0 or rn==0: raise ValueError("zero vectors have no cosine similarity")
    return {"cosine_similarity":dot/math.sqrt(ln*rn)}
