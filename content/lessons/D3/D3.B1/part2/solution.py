def compare_classifiers(candidate_scores, fold_baseline):
    """Identical-fold comparison for the the classifier bake-off project."""
    import math
    if not candidate_scores or not isinstance(candidate_scores,dict): raise ValueError("candidates")
    out={}
    for name,rows in candidate_scores.items():
        if len(rows)!=len(fold_baseline) or len(rows)<2: raise ValueError("folds")
        gaps=[float(a)-float(b) for a,b in zip(rows,fold_baseline)]; m=sum(gaps)/len(gaps); sd=math.sqrt(sum((x-m)**2 for x in gaps)/(len(gaps)-1))
        out[name]={"gap":round(m,12),"se":round(sd/math.sqrt(len(gaps)),12)}
    return out
