def portfolio_mdp_step(weights, action, state_returns, transaction_cost=0.001, gamma=0.99):
    """Integrated boss assessment: Evidence and validation."""
    if len(weights)!=len(action) or len(weights)!=len(state_returns) or not weights: raise ValueError("state, action and returns must agree")
    if any(x<0 for x in action) or abs(sum(action)-1)>1e-9 or not 0<=gamma<=1: raise ValueError("action or discount is invalid")
    turnover=.5*sum(abs(a-w) for a,w in zip(action,weights)); gross=sum(a*r for a,r in zip(action,state_returns)); reward=gross-2*turnover*transaction_cost
    return {"reward":reward,"turnover":turnover,"cost":2*turnover*transaction_cost,"discounted_reward":gamma*reward,"next_weights":[float(a) for a in action]}
