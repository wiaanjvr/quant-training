def mdp_return(rewards, discount=0.9, terminal=False):
    """Mdp return with explicit validation."""
    if not rewards: raise ValueError("at least one reward is required")
    if not 0 <= discount < 1: raise ValueError("discount must be in [0, 1)")
    total=0.0
    for k,r in enumerate(rewards): total += float(discount)**k*float(r)
    return {"return":total,"last_reward":float(rewards[-1]),"horizon":len(rewards),"terminal":bool(terminal)}

example_args = ([1, 2, -1], 0.9)

print("Demo loaded. The function runs, but no experiment variables have been created.")
