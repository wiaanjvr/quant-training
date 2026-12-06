import math

def review_attention(scores, values):
    """Concept recall: dl.transformer_block."""
    if len(scores)!=len(values) or not scores: raise ValueError("scores and values must be equal and non-empty")
    m=max(scores); e=[math.exp(s-m) for s in scores]; w=[v/sum(e) for v in e]
    return {"weights":w,"output":sum(a*b for a,b in zip(w,values)),"row_sum":sum(w)}
