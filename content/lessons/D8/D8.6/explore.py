def actor_critic_advantage(rewards, current_values, next_values, policy_log_prob, discount=0.99, terminal=None):
    """Actor critic advantage with explicit validation."""
    n=len(rewards)
    if not n or not(len(current_values)==len(next_values)==len(policy_log_prob)==n): raise ValueError("trajectory columns are incompatible")
    terminal=terminal or [False]*n
    if len(terminal)!=n: raise ValueError("terminal mask is incompatible")
    advantages=[]
    for r,v,nv,d,lp in zip(rewards,current_values,next_values,terminal,policy_log_prob):
        a=float(r)+(0 if d else float(discount)*float(nv))-float(v); advantages.append(a)
    actor=sum(a*float(lp) for a,lp in zip(advantages,policy_log_prob))/n
    return {"advantages":advantages,"actor_signal":actor,"critic_mse":sum(a*a for a in advantages)/n,"mean_advantage":sum(advantages)/n}

example_args = ([-0.01, 0.03], [0.2, 0.25], [0.25, 0.3], [-1.2, -0.7], 0.99)

print("Demo loaded. The function runs, but no experiment variables have been created.")
