def review_r_d_ml_preprocessing_leakage(fields, decision_date):
    """Recall Train-test contamination through preprocessing with a direct private-wealth example."""
    if not isinstance(fields,list): raise ValueError("fields")
    for f in fields:
        if "name" not in f or "available_on" not in f: raise ValueError("audit fields")
    return [f["name"] for f in fields if str(f["available_on"])>str(decision_date)]
