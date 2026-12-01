def gordon_value(d0, r, g):
    """Dividend growth value: next year's dividend over (r - g)."""
    ...


def growth_slope(d0, r, g):
    """The exact derivative of gordon_value with respect to g."""
    ...


def per_tenth_of_a_point(d0, r, g):
    """Change in value, from the slope, if growth rises by 0.1 percentage point."""
    ...
