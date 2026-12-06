def rl_deployment_decision(agent_return, baseline_return, block_margin, cost, uncertainty):
    """Integrated boss assessment: Decision and limitations."""
    if uncertainty<0 or block_margin<0 or cost<0: raise ValueError("evidence fields must be usable")
    net=float(agent_return)-float(cost); robust=net>float(baseline_return)+1.96*float(uncertainty) and block_margin>=.6
    return {"eligible":robust,"decision":"research-only simulation" if not robust else "controlled shadow deployment","net_increment":net-baseline_return,"caveat":"One simulated market history and historical results are not proof of future client outcomes; execution authority stays with the firm."}
