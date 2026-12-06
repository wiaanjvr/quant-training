def live_signal_diagnosis(research_metrics, live_metrics, coverage_share, discovery_trials=1):
    """Integrated boss assessment: Evidence and validation."""
    if not research_metrics or len(research_metrics)!=len(live_metrics) or not 0<=coverage_share<=1: raise ValueError("metrics and coverage must be usable")
    gaps=[float(a)-float(b) for a,b in zip(research_metrics,live_metrics)]; mean=sum(gaps)/len(gaps)
    return {"gaps":gaps,"mean_decay":mean,"coverage_share":float(coverage_share),"trial_adjusted":mean>1e-12/max(1,int(discovery_trials))**.5,"diagnosis":"drift" if mean>.02 else "uncertain"}
