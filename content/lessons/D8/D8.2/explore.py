import math

def bellman_backup(rewards, continuation, probabilities, discount=0.9):
    """Bellman backup with explicit validation."""
    if not rewards or not(len(rewards)==len(continuation)==len(probabilities)): raise ValueError("transition rows must be equal and non-empty")
    if any(p < 0 for p in probabilities) or not math.isclose(sum(probabilities),1,rel_tol=0,abs_tol=1e-9): raise ValueError("probabilities must sum to one")
    total=sum(float(p)*(float(r)+float(discount)*float(v)) for r,v,p in zip(rewards,continuation,probabilities))
    return {"action_value":total,"immediate":sum(float(p)*float(r) for p,r in zip(probabilities,rewards)),"continuation":float(discount)*sum(float(p)*float(v) for p,v in zip(probabilities,continuation)),"transitions":len(rewards)}

example_args = ([0.04, 0.02], [0.1, 0.6], [0.3, 0.7], 0.9)

print("Demo loaded. The function runs, but no experiment variables have been created.")
