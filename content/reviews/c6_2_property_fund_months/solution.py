def under_water(values):
    """Maximum drawdown, longest time under water in periods, and whether the last value is below its peak."""
    peak, peak_at, deepest, longest = values[0], 0, 0.0, 0
    for i, value in enumerate(values):
        if value >= peak:
            if i - peak_at > 1:
                longest = max(longest, i - peak_at)
            peak, peak_at = value, i
        else:
            deepest = min(deepest, value / peak - 1)
    open_episode = len(values) - 1 - peak_at
    if values[-1] < peak:
        longest = max(longest, open_episode)
    return {"max_drawdown": deepest, "longest": longest, "under_water": values[-1] < peak}
