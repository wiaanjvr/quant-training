def dividend_warning_decision(model_f1, baseline_f1, calibration_error, false_alert_capacity):
    """Early-warning recommendation for the the dividend-cut early warning project."""
    if min(model_f1,baseline_f1,calibration_error)<0 or max(model_f1,baseline_f1)>1 or false_alert_capacity<0: raise ValueError("evidence")
    decision="adviser_review" if model_f1>baseline_f1+.05 and calibration_error<=.05 and false_alert_capacity>=5 else "analyst_rule"
    return {"decision":decision,"use":"Research support for a watch list, not autonomous client advice.","limitations":"The time-ordered history is not proof of a future dividend outcome; base rates, costs and company circumstances can change."}
