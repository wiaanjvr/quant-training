def cosine(left, right):
    if not isinstance(left,list) or not isinstance(right,list) or len(left)!=len(right) or not left:
        raise ValueError("matching non-empty vectors required")
    try:
        from math import isfinite, sqrt
        a=[float(v) for v in left]; b=[float(v) for v in right]
    except (TypeError,ValueError):
        raise ValueError("numeric vectors required") from None
    if not all(isfinite(v) for v in a+b) or not any(a) or not any(b):
        raise ValueError("finite non-zero vectors required")
    return sum(x*y for x,y in zip(a,b))/sqrt(sum(x*x for x in a)*sum(y*y for y in b))
