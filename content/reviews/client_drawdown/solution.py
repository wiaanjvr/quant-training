def max_drawdown(values):
    """Deepest fall from a running peak, as a negative decimal (0.0 if the values never fell)."""
    peak = values[0]
    worst = 0.0
    for value in values:
        if value > peak:
            peak = value
        drawdown = value / peak - 1
        if drawdown < worst:
            worst = drawdown
    return worst


def current_drawdown(values):
    """How far the latest value is below the highest value so far, as a negative decimal."""
    peak = values[0]
    for value in values:
        if value > peak:
            peak = value
    return values[-1] / peak - 1
