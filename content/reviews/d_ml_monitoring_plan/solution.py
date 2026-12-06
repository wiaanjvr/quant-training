def review_drift_action(psi, metric_decay, psi_limit=.1, decay_limit=.05):
    """Concept recall: ml.monitoring_plan."""
    action="stop" if metric_decay>=2*decay_limit else ("investigate" if psi>=psi_limit or metric_decay>=decay_limit else "continue")
    return {"action":action,"data_signal":psi>=psi_limit,"performance_signal":metric_decay>=decay_limit}
