def review_advantage_signal(returns_to_go, baseline, log_prob):
    """Concept recall: rl.variance_baselines."""
    a=float(returns_to_go)-float(baseline); return {"advantage":a,"policy_signal":a*float(log_prob),"squared_advantage":a*a}
