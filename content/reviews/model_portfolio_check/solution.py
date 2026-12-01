def target_amounts(weights, portfolio_value):
    """Dict of asset class -> target amount (weight x value). Raises ValueError for an unusable model."""
    if portfolio_value <= 0:
        raise ValueError(f"portfolio value must be positive, got {portfolio_value}")
    if len(weights) == 0:
        raise ValueError("the model has no asset classes")
    for asset_class, weight in weights.items():
        if weight < 0 or weight > 1:
            raise ValueError(f"weight for {asset_class} must be between 0 and 1, got {weight}")
    total = sum(weights.values())
    if abs(total - 1) > 0.0001:
        raise ValueError(f"weights add up to {total:.4f}, not 1")
    return {asset_class: weight * portfolio_value for asset_class, weight in weights.items()}


def proposal_amounts(models, portfolio_value):
    """Dict of model name -> target amounts. Raises ValueError naming the first model that is refused."""
    amounts = {}
    for name, weights in models.items():
        try:
            amounts[name] = target_amounts(weights, portfolio_value)
        except ValueError as error:
            raise ValueError(f"{name}: {error}") from error
    return amounts
