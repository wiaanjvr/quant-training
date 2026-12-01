def gordon_value(d0, r, g):
    """Dividend growth value: next year's dividend over (r - g)."""
    if g >= r:
        raise ValueError("growth must be below the required return")
    return d0 * (1 + g) / (r - g)


def growth_slope(d0, r, g):
    """The exact derivative of gordon_value with respect to g: quotient rule, simplified."""
    if g >= r:
        raise ValueError("growth must be below the required return")
    # (D0 (r - g) - D0 (1 + g)(-1)) / (r - g)^2 = D0 (1 + r) / (r - g)^2
    return d0 * (1 + r) / (r - g) ** 2


def per_tenth_of_a_point(d0, r, g):
    """Change in value, from the slope, if growth rises by 0.1 percentage point."""
    return growth_slope(d0, r, g) * 0.001


print(round(gordon_value(3.3283, 0.07, 0.03), 2), round(per_tenth_of_a_point(3.3283, 0.07, 0.03), 4))
