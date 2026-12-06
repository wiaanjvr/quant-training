def permutation_importance(baseline_loss, permuted_losses):
    """Permutation importance with explicit validation."""
    if baseline_loss < 0 or not permuted_losses: raise ValueError("loss inputs are invalid")
    vals=[float(v)-float(baseline_loss) for v in permuted_losses]
    order=sorted(range(len(vals)),key=lambda i:vals[i],reverse=True)
    return {"importance":vals,"ranking":order,"mean_importance":sum(vals)/len(vals),"largest":max(vals)}

example_args = (0.2, [0.25, 0.4, 0.18])

print("Demo loaded. The function runs, but no experiment variables have been created.")
