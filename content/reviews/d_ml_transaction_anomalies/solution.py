def review_zscore_triage(scores, threshold, capacity):
    """Concept recall: ml.transaction_anomalies."""
    if not scores or capacity<1: raise ValueError("triage inputs are invalid")
    kept=sorted([float(s) for s in scores if s>=threshold],reverse=True)[:capacity]; return {"alerts":kept,"count":len(kept),"suppressed":len(scores)-len(kept)}
