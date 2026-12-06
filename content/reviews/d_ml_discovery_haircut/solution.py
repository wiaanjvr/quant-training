def review_multiple_testing(trials, p_values, alpha=.05):
    """Concept recall: ml.discovery_haircut."""
    if trials<1 or not p_values: raise ValueError("trial inputs are invalid")
    return {"expected_false":trials*alpha,"nominal":sum(p<=alpha for p in p_values),"bonferroni":sum(p<=alpha/trials for p in p_values)}
