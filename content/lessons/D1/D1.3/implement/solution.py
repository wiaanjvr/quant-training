def diagnose_learning_curve(train_losses, validation_losses):
    """Diagnose the train and validation curve."""
    if len(train_losses) != len(validation_losses) or len(train_losses) < 2:
        raise ValueError("loss vectors must align and contain at least two points")
    train = [float(value) for value in train_losses]
    validation = [float(value) for value in validation_losses]
    if any(value < 0 for value in train + validation):
        raise ValueError("losses must be non-negative")
    gap = validation[-1] - train[-1]
    if train[-1] > 0.15 and abs(gap) < 0.04:
        return "underfitting"
    if gap > 0.05 and train[-1] < train[0]:
        return "overfitting"
    return "balanced"
