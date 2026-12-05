def factor_split(mean_excess, loadings, factor_means):
    """Each factor's contribution to the mean excess return, and the alpha the factors leave."""
    split = {name: loadings[name] * factor_means[name] for name in loadings}
    split["alpha"] = mean_excess - sum(split.values())
    return split
