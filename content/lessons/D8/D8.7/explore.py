def portfolio_transition(weights, target, asset_returns, transaction_cost=0.001):
    """Portfolio transition with explicit validation."""
    n=len(weights)
    if not n or not(len(target)==len(asset_returns)==n): raise ValueError("weights, target and returns must have equal non-zero length")
    if any(v<0 for v in weights+target) or abs(sum(weights)-1)>1e-9 or abs(sum(target)-1)>1e-9: raise ValueError("weights must be long-only and sum to one")
    grown=[float(w)*(1+float(r)) for w,r in zip(weights,asset_returns)]; value=sum(grown); drift=[x/value for x in grown]
    turnover=.5*sum(abs(a-b) for a,b in zip(target,drift)); cost=2*turnover*float(transaction_cost)
    gross=sum(float(t)*float(r) for t,r in zip(target,asset_returns))-sum(float(w)*float(r) for w,r in zip(weights,asset_returns))
    return {"drifted":drift,"turnover":turnover,"cost":cost,"net_before_drift":gross-cost,"trade_weights":[float(t)-d for t,d in zip(target,drift)]}

example_args = ([0.6, 0.4], [0.5, 0.5], [0.1, -0.02], 0.001)

print("Demo loaded. The function runs, but no experiment variables have been created.")
