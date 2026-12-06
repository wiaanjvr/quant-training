def review_r_d_ml_random_forest(probabilities, threshold=0.5):
    """Recall Random forests with a direct private-wealth example."""
    if not probabilities or not 0<=threshold<=1: raise ValueError("probability")
    p=list(map(float,probabilities)); return {"mean":sum(p)/len(p),"class":int(sum(p)/len(p)>=threshold)}
