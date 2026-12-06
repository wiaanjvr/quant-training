def reinforce_weights(probabilities, selected, returns, baseline, learning_rate=0.1):
    """Reinforce weights with explicit validation."""
    if not probabilities or not(len(selected)==len(returns)==len(baseline)==len(probabilities)): raise ValueError("trajectory columns are incompatible")
    changes=[]
    for probs,a,g,b in zip(probabilities,selected,returns,baseline):
        if a < 0 or a >= len(probs) or abs(sum(probs)-1)>1e-8 or min(probs)<=0: raise ValueError("selected action or probabilities are invalid")
        changes.append(float(learning_rate)*(float(g)-float(b))/float(probs[a]))
    return {"weights":changes,"mean_advantage":sum(float(g)-float(b) for g,b in zip(returns,baseline))/len(changes),"absolute_scale":sum(abs(x) for x in changes)/len(changes),"steps":len(changes)}

example_args = ([[0.25, 0.75], [0.4, 0.6]], [0, 1], [0.6, -0.1], [0.2, 0.0], 0.1)

print("Demo loaded. The function runs, but no experiment variables have been created.")
