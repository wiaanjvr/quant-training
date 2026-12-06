def review_shap_additivity(baseline, contributions, prediction):
    """Concept recall: ml.global_local_explanations."""
    total=float(baseline)+sum(contributions); return {"explained":total,"residual":float(prediction)-total,"additive":abs(float(prediction)-total)<1e-9}
