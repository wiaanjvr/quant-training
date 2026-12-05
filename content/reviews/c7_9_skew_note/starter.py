def skew_points(smile, spot):
    """Implied volatility at the strike nearest 90% of spot less that nearest 110%, in volatility points."""
    ...


def steepened(old_points, new_points, threshold=0.5):
    """True when the skew rose by more than `threshold` points."""
    ...
