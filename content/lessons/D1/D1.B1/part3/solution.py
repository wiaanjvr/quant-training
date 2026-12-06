def vendor_decision(leakage_found, mean_gap, se, calibration_error):
    """Deployment decision for the the leaking model project."""
    if se<0 or calibration_error<0: raise ValueError("uncertainty")
    return {"decision":"reject" if leakage_found or mean_gap<=2*se or calibration_error>.05 else "research_only","limitations":"The repaired historical score is not proof of future performance; leakage controls, calibration, costs and regime change still require review."}
