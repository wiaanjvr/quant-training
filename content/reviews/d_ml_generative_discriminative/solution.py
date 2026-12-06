def review_r_d_ml_generative_discriminative(prior, likelihood_one, likelihood_zero):
    """Recall Generative versus discriminative models with a direct private-wealth example."""
    import math
    p=float(prior); a=list(map(float,likelihood_one)); b=list(map(float,likelihood_zero))
    if not 0<p<1 or len(a)!=len(b) or any(not 0<v<=1 for v in a+b): raise ValueError("probability")
    z=math.log(p/(1-p))+sum(math.log(x/y) for x,y in zip(a,b)); return z
