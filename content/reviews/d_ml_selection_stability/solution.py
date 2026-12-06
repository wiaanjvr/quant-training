def review_r_d_ml_selection_stability(sets, threshold):
    """Recall Stability of selected features with a direct private-wealth example."""
    if not sets or not 0<=threshold<=1: raise ValueError("selection history")
    names=set().union(*map(set,sets)); return sorted(n for n in names if sum(n in s for s in sets)/len(sets)>=threshold)
