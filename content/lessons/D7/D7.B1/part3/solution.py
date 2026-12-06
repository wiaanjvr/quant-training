def network_committee_decision(model_mse, ridge_mse, naive_mse, uncertainty, costs=0.0):
    """Integrated boss assessment: Decision and limitations."""
    if uncertainty<=0 or min(model_mse,ridge_mse,naive_mse)<0 or costs<0: raise ValueError("metrics, uncertainty and costs must be usable")
    eligible=float(model_mse)+float(costs) < min(float(ridge_mse),float(naive_mse))-1.96*float(uncertainty)
    return {"eligible":eligible,"decision":"limited research pilot" if eligible else "retain simpler model","best_mse":min(model_mse,ridge_mse,naive_mse),"caveat":"Historical predictive performance is not proof of future results and client authority remains with the firm."}
