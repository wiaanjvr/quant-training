def permutation_importance(baseline_loss, permuted_losses):
    """Calculate one permutation importance."""
    import math
    base = float(baseline_loss)
    losses = [float(value) for value in permuted_losses]
    if not losses or base < 0 or any(value < 0 or not math.isfinite(value) for value in [base] + losses):
        raise ValueError("losses must be finite, non-negative and non-empty")
    return sum(losses) / len(losses) - base
