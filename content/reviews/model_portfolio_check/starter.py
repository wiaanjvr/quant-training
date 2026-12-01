def target_amounts(weights, portfolio_value):
    """Dict of asset class -> target amount (weight x value). Raises ValueError for an unusable model."""
    ...


def proposal_amounts(models, portfolio_value):
    """Dict of model name -> target amounts. Raises ValueError naming the first model that is refused."""
    ...
