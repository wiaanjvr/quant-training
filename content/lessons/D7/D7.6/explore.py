import math

def regularisation_report(train_losses, validation_losses, weights, keep_probability=0.8):
    """Regularisation report with explicit validation."""
    if not train_losses or len(train_losses)!=len(validation_losses): raise ValueError("loss histories must be non-empty and equal length")
    q=float(keep_probability)
    if not 0 < q <= 1: raise ValueError("keep_probability must be in (0, 1]")
    best=min(range(len(validation_losses)),key=lambda i:validation_losses[i])
    norm=math.sqrt(sum(float(w)*float(w) for w in weights))
    gap=float(train_losses[best])-float(validation_losses[best])
    return {"best_epoch":best+1,"best_validation":float(validation_losses[best]),"weight_norm":norm,"retained_fraction":q,"train_validation_gap":gap}

example_args = ([0.8, 0.5, 0.2, 0.1], [0.9, 0.55, 0.5, 0.7], [0.2, -0.3, 0.1], 0.8)

print("Demo loaded. The function runs, but no experiment variables have been created.")
