def review_rebalance_cost(weights, target, cost_rate):
    """Concept recall: rl.rl_vs_classical."""
    if len(weights)!=len(target) or not weights or cost_rate<0 or abs(sum(weights)-1)>1e-9 or abs(sum(target)-1)>1e-9: raise ValueError("portfolio inputs are invalid")
    turn=.5*sum(abs(a-b) for a,b in zip(weights,target)); return {"turnover":turn,"cost":turn*2*float(cost_rate),"one_way":sum(max(t-w,0) for w,t in zip(weights,target))}
