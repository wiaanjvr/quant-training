def investment_model_decision(decay, net_increment, psi, explanation_stability, costs_stable):
    """Integrated boss assessment: Decision and limitations."""
    if not 0<=psi or not 0<=explanation_stability<=1: raise ValueError("monitoring inputs are invalid")
    retire=net_increment<=0 and decay>0; retrain=net_increment>0 and psi>.25 and explanation_stability>=.7 and costs_stable
    decision="retire" if retire else ("retrain and revalidate" if retrain else "keep on controlled review")
    return {"decision":decision,"retrain":retrain,"retire":retire,"caveat":"Historical performance is not proof of future results; monitor costs, drift and explanation stability before any client use."}
