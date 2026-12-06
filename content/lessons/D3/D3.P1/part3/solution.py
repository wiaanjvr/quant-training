def quality_project_decision(accuracy, baseline_accuracy, calibration_error, low_recall_groups):
    """Research handoff for the stock classification models project."""
    if min(accuracy,baseline_accuracy,calibration_error)<0 or max(accuracy,baseline_accuracy)>1 or not isinstance(low_recall_groups,list): raise ValueError("evidence")
    decision="pilot_review_filter" if accuracy>baseline_accuracy+.05 and calibration_error<.05 and not low_recall_groups else "research_only"
    return {"decision":decision,"reason":"The time-grouped evidence exceeds a naive tier rule without a detected low-recall group." if decision.startswith("pilot") else "The evidence is insufficient for a stable quarterly filter.","limitations":"Historical tier performance is not proof of future quality or return; analyst review, regime change and missing filings remain material."}
