def review_r_d_ml_gbm_tuning(inner_best, outer_score):
    """Recall Tuning boosted trees without fooling yourself with a direct private-wealth example."""
    a=float(inner_best); b=float(outer_score)
    if not 0<=a<=1 or not 0<=b<=1: raise ValueError("scores")
    return {"selection_score":a,"honest_score":b,"gap":round(a-b,12)}
