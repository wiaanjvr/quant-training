def audit_features(features, decision_date):
    """Leakage audit for the the leaking model project."""
    if not isinstance(features,list) or not features: raise ValueError("features")
    seen=[]
    for f in features:
        if not isinstance(f,dict) or not {"name","available_on","scope"}<=f.keys(): raise ValueError("feature record")
        if str(f["available_on"])>str(decision_date) or f["scope"]!="point_in_time": seen.append(f["name"])
    return {"leaked":seen,"usable":[f["name"] for f in features if f["name"] not in seen],"leakage_found":bool(seen)}
