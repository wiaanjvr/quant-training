def drift_and_cost_report(reference_psi, live_psi, gross_spread, turnover, transaction_cost):
    """Integrated boss assessment: Implementation."""
    if min(reference_psi,live_psi,gross_spread,transaction_cost,turnover)<0: raise ValueError("all report inputs must be non-negative")
    net=float(gross_spread)-2*float(turnover)*float(transaction_cost)
    return {"psi_change":float(live_psi)-float(reference_psi),"net_spread":net,"turnover":float(turnover),"action":"retire" if net<=0 else ("investigate" if live_psi>reference_psi+0.1 else "continue-monitoring")}
