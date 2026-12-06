def review_r_d_ml_inference_vs_prediction(fold_scores):
    """Recall Explaining versus predicting with a direct private-wealth example."""
    import math
    if len(fold_scores)<2: raise ValueError("folds")
    x=list(map(float,fold_scores)); m=sum(x)/len(x); sd=math.sqrt(sum((v-m)**2 for v in x)/(len(x)-1)); return {"mean":round(m,12),"se":round(sd/math.sqrt(len(x)),12)}
