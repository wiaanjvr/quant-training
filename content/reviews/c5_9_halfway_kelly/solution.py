def guardrail_size(probability, upside, downside, fraction, cap):
    """Half or another fraction of binary Kelly, with a mandate cap."""
    if not 0 <= probability <= 1:
        raise ValueError("probability must be in [0, 1]")
    if upside <= 0 or downside <= 0:
        raise ValueError("upside and downside must be positive")
    if not 0 <= fraction <= 1 or cap < 0:
        raise ValueError("fraction and cap are outside their ranges")
    full = max(0.0, probability / downside - (1 - probability) / upside)
    return float(min(cap, fraction * full))


print(guardrail_size(0.5625, 0.08, 0.10, 0.50, 0.075))
