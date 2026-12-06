def dqn_targets(rewards, next_q_values, dones, online_q, discount=0.99):
    """Dqn targets with explicit validation."""
    n=len(rewards)
    if not n or not(len(next_q_values)==len(dones)==len(online_q)==n): raise ValueError("batch columns must be equal and non-empty")
    targets=[]; errors=[]
    for r,nq,d,q in zip(rewards,next_q_values,dones,online_q):
        target=float(r) + (0.0 if d else float(discount)*max(nq)); targets.append(target); errors.append(q-target)
    return {"targets":targets,"mean_td_error":sum(errors)/n,"mean_squared_td":sum(e*e for e in errors)/n,"terminal_targets":sum(1 for d in dones if d)}

example_args = ([0.1, -0.2], [[1, 2], [3, 1]], [False, True], [1.5, 0.2], 0.99)

print("Demo loaded. The function runs, but no experiment variables have been created.")
